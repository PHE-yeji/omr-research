"""Prototype exact source timeline for actual numbered subgroups and voices."""
import collections,json,sys,xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round18'),str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT.parent/'optimal-omr/scripts')]
from source_subbeams import discover
from shared_up_quarter import read as shared
from score_mapping import align
from source_assignment import assign
from repair_octave import written_index
from xml_events import analyze
folder=ROOT/'round17/op27-full-entry';case=folder/'baseline/page-04';gray=cv2.imread(str(case/'source.png'),0);s=json.loads((folder/'page-04/augmented-segmentation.json').read_text());b=json.loads((folder/'page-04/beam-graph.json').read_text());g=json.loads((folder/'page-04/source-events.json').read_text());sub=discover(gray,b)
notes,reject=align(ET.parse(case/'source.musicxml').getroot(),json.loads((case/'tokens.json').read_text()));assert not reject
aa,_=assign(notes,s,g['octave_spans'],gray,2,{1:0},written_index);owned={a['head_id']:(notes[i],a)for i,a in aa.items()}
decoded={h['head_id']:(a,h)for a in g['attacks']for h in a['heads']};groups={v['id']:v for v in sub['groups']};actual=[]
for digit in sub['digits']:
    group=groups[digit['beam_id']];value=digit['classification']['value'];ids=[h for a in group['attacks']for h in a['head_ids']]
    if value!=group['attack_count']or value!=3 or not all(i in decoded for i in ids):continue
    loc={(decoded[i][0]['measure'],decoded[i][0]['staff'])for i in ids}
    if len(loc)!=1:continue
    mi,staff=next(iter(loc));actual.append({'measure':mi,'staff':staff,'head_ids':ids,'parent_beam_id':group['parent_beam_id'],'level':group['physical_beam_count'],'digit':digit})
plans=[]
for mi in sorted({p['measure']for p in actual}):
    gg=[p for p in actual if p['measure']==mi];attacks=[a for a in g['attacks']if a['measure']==mi]
    if len(gg)<2:continue
    assigned={h:p for p in gg for h in p['head_ids']};timeline=[];ends={}
    for staff in ['1','2']:
        cursor=Fraction(0)
        for a in sorted((a for a in attacks if a['staff']==staff),key=lambda a:a['x']):
            if len(a['heads'])!=1:continue
            h=a['heads'][0];group=assigned.get(h['head_id']);level=group['level']if group else a['physical_beam_count'];duration=Fraction(1,2**level)*(Fraction(2,3)if group else 1)
            timeline.append({'head_id':h['head_id'],'staff':staff,'onset':str(cursor),'duration':str(duration),'actual_notes':3 if group else None,'normal_notes':2 if group else None,'type':{1:'eighth',2:'16th',3:'32nd'}.get(level),'pitch_source':h});cursor+=duration
        ends[staff]=str(cursor)
    sustains=[]
    for e in timeline:
        h=s['heads'][e['head_id']];a=decoded[e['head_id']][0];beam=next(v for v in b['beams']if v['id']==a['beam_id'])
        v=shared(gray,h,s['staffs'][a['staff_index']],beam,b['unit'])
        if v:sustains.append({'head_id':e['head_id'],'staff':e['staff'],'onset':e['onset'],'duration':v['duration_quarters'],'proof':v})
    plans.append({'measure':mi,'groups':gg,'timeline':timeline,'endpoints':ends,'actual_shared_quarters':sustains})
(ROOT/'round18/partial-proposals.json').write_text(json.dumps(plans,indent=2));print(json.dumps([{'measure':p['measure'],'groups':len(p['groups']),'ends':p['endpoints'],'sustains':[(e['head_id'],e['onset'])for e in p['actual_shared_quarters']]}for p in plans],indent=2))
