"""Pitch-agnostic complete-beam binding, then independent ledger correction.

Already owned neighbours seed the stream. Monotone x correspondence must be
unique; a wrong decoder pitch or vertical attention coordinate cannot veto a
real source head. Actual source contacts and independent ledger anchors are
required before any correction. No reference score is read.
"""
import collections,copy,itertools,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT/'accidental-cnn'),str(ROOT.parent/'optimal-omr/scripts')]
from score_mapping import align,read_notes
from source_assignment import assign,head_spans
from source_cadenza import tokens_with_context,key_alter
from repair_octave import written_index
from ledger_pitch import read as ledger
from source_continuous_stacks import read as rails
from source_clock import head_ink
from glyph_reader import GlyphReader
from normalize_musicxml import normalize

def plan(image,primary,tokens,segmentation,beams,spans,glyph_model):
    gray=cv2.imread(str(image),0);root=ET.parse(primary).getroot();tt=json.loads(Path(tokens).read_text());notes,reject=align(root,tt)
    if reject:raise ValueError('Original source provenance required')
    offsets={};off=0
    for pi,p in enumerate(root.findall('part'),1):offsets[pi]=off;off+=int(p.findtext('measure/attributes/staves','1'))
    assignments,_=assign(notes,segmentation,spans,gray,off,offsets,written_index);owned={a['head_id']:(i,notes[i],a)for i,a in assignments.items()if not a['assignment_ambiguous']and not a.get('reading_order_conflict')}
    contexts={(c['part'],c['token_index']):c for c in tokens_with_context(tt,segmentation['staffs'],off)};u=beams['unit'];groups=[];rejected=[]
    for b in beams['beams']:
        aa=sorted(b['attacks'],key=lambda a:a['stem_x'])
        if len(aa)<3 or any(len(a['head_ids'])!=1 for a in aa):continue
        ids=[a['head_ids'][0]for a in aa]
        if len(ids)!=len(set(ids)):continue
        anchors=[owned[h]for h in ids if h in owned];votes=collections.Counter((n['part'],n['measure'],n['staff'],n['voice'],a['staff_index'],n['clef'])for i,n,a in anchors)
        if not votes:continue
        context,count=votes.most_common(1)[0]
        if count<2 or any(k!=context for k in votes):continue
        pi,mi,staff,voice,si,clef=context;heads=[segmentation['heads'][h]for h in ids];xmin,xmax=heads[0]['center'][0],heads[-1]['center'][0];candidates=[]
        for ni,n in enumerate(notes):
            point=n['token'].get('image_coordinates');c=contexts.get((n['part'],n['token']['token_index']))
            if n['grace']or n['chord']or point is None or c is None or (n['part'],n['measure'],n['staff'],n['voice'],c['staff_index'],n['clef'])!=context:continue
            if not xmin-1.8*u<point[0]<xmax+1.8*u:continue
            # A source-owned token on a different actual rail is not an
            # interchangeable candidate merely because its attention is near.
            a=assignments.get(ni)
            if a and not a['assignment_ambiguous']and not a.get('reading_order_conflict')and a['head_id']not in ids:continue
            candidates.append((ni,n))
        candidates.sort(key=lambda row:row[1]['token']['token_index'])
        if not len(aa)<=len(candidates)<=len(aa)+2:continue
        trials=[]
        for combo in itertools.combinations(candidates,len(aa)):
            cost=0;valid=True
            for index,(h,(ni,n))in enumerate(zip(heads,combo)):
                dx=abs(h['center'][0]-n['token']['image_coordinates'][0])/u
                if dx>1.8:valid=False;break
                a=assignments.get(ni)
                if a and not a['assignment_ambiguous']and not a.get('reading_order_conflict')and a['head_id']in ids and a['head_id']!=ids[index]:valid=False;break
                cost+=dx*dx
            if valid:trials.append((cost,combo))
        trials.sort(key=lambda v:v[0])
        if not trials or len(trials)>1 and trials[1][0]-trials[0][0]<.8:continue
        mapped=trials[0][1];proof=rails(gray,b,u)
        if proof is None:continue
        geometry=[];changes=[];valid=True
        for hi,h,(ni,n)in zip(ids,heads,mapped):
            if not head_ink(gray,{'head':h},u)['accepted']:valid=False;break
            geo=ledger(h,segmentation['staffs'][si],clef,gray)
            if geo is None or geo['residual']>.25:valid=False;break
            scope=head_spans(h['center'],si,spans)
            # Open/misowned octave context is not silently ignored.
            if scope:valid=False;break
            index=geo['index'];step='CDEFGAB'[index%7];octave=index//7;geometry.append({'head_id':hi,'note_ordinal':ni,'geometry':geo})
            if (step,octave)!=(n['step'],n['octave']):
                if len(geo['evidence'].get('ledger_strokes',[]))<2:valid=False;break
                changes.append({'head_id':hi,'note_ordinal':ni,'token_index':n['token']['token_index'],'part':pi,'measure':mi,'staff':staff,'voice':voice,'old_pitch':[n['step'],n['alter'],n['octave']],'new_step':step,'new_octave':octave,'geometry':geo})
        if not valid or not changes:continue
        # Exclude the preceding source head's right edge, rather than only
        # its centre; a surviving oval fragment can resemble an accidental.
        boundaries={hi:segmentation['heads'][ids[j-1]]['center'][0]+segmentation['heads'][ids[j-1]]['size'][0]/2+.1*u for j,hi in enumerate(ids)if j}
        classified=GlyphReader(glyph_model).read(gray,segmentation['heads'],u,boundaries)
        keys=[int(k.text)for m in root.findall('part')[pi-1].findall('measure')[:mi]for k in m.findall('attributes/key/fifths')];fifths=keys[-1]if keys else 0
        for p in changes:
            glyph=classified[p['head_id']]
            if glyph['kind']!='none':continue
            alter=key_alter(p['new_step'],fifths)
            earlier=[n for n in notes if(n['part'],n['measure'],n['staff'],n['step'],n['octave'])==(pi,mi,staff,p['new_step'],p['new_octave'])and n['token']['token_index']<p['token_index']]
            if any(n['alter']!=alter for n in earlier):continue
            groups.append({**p,'new_alter':alter,'beam_id':b['id'],'actual_beam':proof,'actual_group_identity':geometry,'glyph':glyph,'reference_used':False})
    unique={}
    for p in groups:
        key=p['note_ordinal'];old=unique.get(key)
        if old and(old['new_step'],old['new_alter'],old['new_octave'])!=(p['new_step'],p['new_alter'],p['new_octave']):unique[key]=None
        elif key not in unique:unique[key]=p
    return {'proposals':[p for p in unique.values()if p is not None],'primary':str(primary),'source':str(image),'reference_used':False}

def apply(p,candidate,output):
    root=ET.parse(candidate).getroot();old=read_notes(ET.parse(p['primary']).getroot());new=read_notes(root);bykey=collections.defaultdict(list)
    def key(n):return tuple(n[k]for k in['part','measure','staff','voice','onset','duration','grace','chord','step','alter','octave'])
    for n in new:bykey[key(n)].append(n)
    changed=[]
    for prop in p['proposals']:
        row=old[prop['note_ordinal']];matches=bykey[key(row)]
        if len(matches)!=1:continue
        pitch=matches[0]['node'].find('pitch');pitch.find('step').text=prop['new_step'];pitch.find('octave').text=str(prop['new_octave']);a=pitch.find('alter')
        if a is None:a=ET.SubElement(pitch,'alter')
        a.text=str(prop['new_alter'])
        for e in matches[0]['node'].findall('accidental'):matches[0]['node'].remove(e)
        changed.append(prop)
    ET.ElementTree(root).write(output,encoding='utf-8',xml_declaration=True);normalize(output,output);return {'changes':changed,'reference_used':False}

if __name__=='__main__':
    C=ROOT/'round20/first-inference/baseline/page-04';CACHE=ROOT/'round20/first-inference/page-04';OUT=ROOT/'round22/pitch-v1';OUT.mkdir(exist_ok=True)
    s=json.loads((CACHE/'augmented-segmentation.json').read_text());b=json.loads((CACHE/'beam-graph.json').read_text());sp=json.loads((CACHE/'source-events.json').read_text())['octave_spans'];p=plan(C/'source.png',C/'source.musicxml',C/'tokens.json',s,b,sp,ROOT/'accidental-cnn/experiment3/model.pt');(OUT/'plan.json').write_text(json.dumps(p,indent=2));a=apply(p,ROOT/'round21/runner-page04-final/page-04/source.candidate.musicxml',OUT/'candidate.musicxml');(OUT/'audit.json').write_text(json.dumps(a,indent=2));print([(c['measure'],c['token_index'],c['old_pitch'],[c['new_step'],c['new_alter'],c['new_octave']])for c in a['changes']])
