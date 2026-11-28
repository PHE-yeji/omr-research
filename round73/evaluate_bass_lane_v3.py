"""Independent complete-vocal-lane note/rhythm controls; retain all errors."""
import collections
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'round72'),str(ROOT/'scripts'),str(ROOT.parent/'optimal-omr/scripts')]
from source_system_fragments import replay_all_notes
from octave_lines import staff_lines
from xml_events import analyze
from copisteria_replay import reading
from copisteria import write

load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
FIELDS=['bar_in_system','step','alter','octave','onset','duration','grace','rest']
def simplified(e,bar):
    return {k:v for k,v in {'bar_in_system':bar,'step':e['step'],'alter':int(e['alter']),
        'octave':None if e['octave']is None else int(e['octave']),
        'onset':e['onset'],'duration':e['duration'],'grace':e['grace'],'rest':e['rest']}.items()}

def source_staff(reference):
    homr=ROOT/f'round72/homr-first-v1/{reference["work"]}/page-{reference["page"]:02}'
    seg=load(homr/'segmentation.json');st=seg['staffs'][reference['physical_staff_index']]
    return homr,seg,st

def from_copisteria(reference,cohort):
    homr,seg,physical=source_staff(reference)
    case=ROOT/f'round73/copisteria-first-v1/{reference["work"]}/page-{reference["page"]:02}'
    rd=reading(case)
    x=np.mean([q['source_lines'][0][0]for q in physical['points']]);ys=staff_lines(physical,x)
    u=float(np.mean(np.diff(ys)))
    matches=[i for i,s in enumerate(rd.layout.staves)if max(abs(s.y0-ys[0]),abs(s.y1-ys[-1]))<.5*u]
    assert len(matches)==1
    si=matches[0];sy=rd.layout.staves[si].system
    plans=write._plan_parts(rd);mapping=write._align_systems(rd,plans)[sy]
    locations=[(pi,ki+1)for pi,p in enumerate(plans,1)for ki,pos in enumerate(p.staves)if mapping.get(pos)==si]
    assert len(locations)==1
    pi,staff=locations[0]
    lengths=[1+max((max(c)for c in s.columns if c),default=-1)for s in rd.layout.systems]
    first=sum(lengths[:sy])+1;end=first+lengths[sy]
    target=ROOT/f'round73/{cohort}/{reference["work"]}/page-{reference["page"]:02}'
    candidate=target/('source.musicxml'if cohort=='copisteria-first-v1'else'candidate.musicxml')
    records=[simplified(e,e['measure_index']-first+1)for e in analyze(candidate)[1]
        if e['part']==pi and int(e['staff'])==staff and first<=e['measure_index']<end]
    return records,{'candidate':str(candidate),'source_staff':si,'source_system':sy,
                    'candidate_part':pi,'candidate_staff':staff,'candidate_measure_indices':[first,end-1]}

def from_homr(reference):
    case,seg,physical=source_staff(reference)
    root=ET.parse(case/'source.musicxml').getroot();tokens=load(case/'tokens.json')
    ownership=replay_all_notes(root,tokens)
    notes=list(root.iter('note'));events=analyze(case/'source.musicxml')[1]
    assert len(events)==len(notes)
    selected=[]
    for n,e in zip(notes,events):
        pi,ti=ownership[id(n)];token=tokens[pi][ti];point=token.get('image_coordinates')
        if point is None:continue
        x,y=point
        distances=[abs(np.mean(staff_lines(st,x))-y)for st in seg['staffs']]
        si=int(np.argmin(distances))
        if si==reference['physical_staff_index']:
            selected.append(e)
    measures=sorted({e['measure_index']for e in selected})
    return [simplified(e,measures.index(e['measure_index'])+1)for e in selected],{
        'candidate':str(case/'source.musicxml'),'selected_candidate_measure_indices':measures,
        'staff_membership_basis':'exact note/rest writer token identity plus physical staff attention region'}

def signature(e):return tuple(e[k]for k in FIELDS)
def lcs(a,b):
    previous=[0]*(len(b)+1)
    for x in a:
        current=[0]
        for j,y in enumerate(b,1):
            current.append(previous[j-1]+1 if signature(x)==signature(y)else max(previous[j],current[-1]))
        previous=current
    return previous[-1]

def main():
    output=ROOT/'round73/bass-lane-evaluation-v3';output.mkdir(exist_ok=False)
    reference=ROOT/'round73/bass-lane-reference-v2.json'
    rows=[]
    for control in load(reference)['cases']:
        image=ROOT/f'round72/pages/{control["work"]}/page-{control["page"]:02}/source.png'
        assert hashlib.sha256(image.read_bytes()).hexdigest()==control['source_image_sha256']
        for engine in ['homr','copisteria-first-v1','source-pitch-candidates-v2']:
            events,source=from_homr(control)if engine=='homr'else from_copisteria(control,engine)
            events=[e for e in events if not e['rest']]
            expected=control['events'];matches=lcs(expected,events)
            rows.append({'work':control['work'],'page':control['page'],'engine':engine,
                'expected':len(expected),'observed':len(events),'strict_ordered_matches':matches,
                'full_equal':events==expected,'reference_events':expected,'observed_events':events,
                'provenance':source,'full_score_accuracy_verified':False})
    result={'controls':rows,'reference_sha256':hashlib.sha256(reference.read_bytes()).hexdigest(),
            'one_complete_printed_bass_staff_control':True,
            'whole_score_perfect_support_verified':False,'development_not_blind_holdout':True}
    (output/'results.json').write_text(json.dumps(result,indent=2))
    print(json.dumps([{k:v for k,v in r.items()if k not in ['reference_events','observed_events','provenance']}for r in rows],indent=2))

if __name__=='__main__':main()
