"""Read clef context by musical time even when XML voices use backups."""
import collections
from fractions import Fraction as F
from score_mapping import read_notes
def clef_events(root):
    result={}
    for pi,part in enumerate(root.findall('part'),1):
        division=1
        for mi,m in enumerate(part.findall('measure'),1):
            cursor=F(0);events=[]
            for child in m:
                if child.tag=='attributes':
                    if child.findtext('divisions'):division=int(child.findtext('divisions'))
                    for c in child.findall('clef'):events.append({'onset':str(cursor),'staff':c.get('number','1'),'clef':(c.findtext('sign'),int(c.findtext('line','2')),int(c.findtext('clef-octave-change','0')))})
                elif child.tag in ['backup','forward']:cursor+=F(int(child.findtext('duration','0')),division)*(-1 if child.tag=='backup'else 1)
                elif child.tag=='note'and child.find('chord')is None and child.find('grace')is None:cursor+=F(int(child.findtext('duration','0')),division)
            result[(pi,mi)]=events
    return result
def read(root):
    notes=read_notes(root);events=clef_events(root);contexts={}
    for pi,part in enumerate(root.findall('part'),1):
        inherited={}
        for mi,m in enumerate(part.findall('measure'),1):
            ee=events[(pi,mi)];positions=collections.defaultdict(set)
            for e in ee:positions[(e['staff'],e['onset'])].add(e['clef'])
            if any(len(values)>1 for values in positions.values()):raise ValueError('Conflicting simultaneous physical clef events')
            contexts[(pi,mi)]=(dict(inherited),ee)
            for e in sorted(ee,key=lambda e:F(e['onset'])):inherited[e['staff']]=e['clef']
    for n in notes:
        inherited,ee=contexts[(n['part'],n['measure'])];eligible=[e for e in ee if e['staff']==n['staff']and F(e['onset'])<=F(n['onset'])]
        n['clef']=max(eligible,key=lambda e:F(e['onset']))['clef']if eligible else inherited.get(n['staff'])
    return notes
