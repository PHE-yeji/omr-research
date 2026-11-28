"""Diagnostic actual source geometry for the misclassified measured passage."""
import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from score_mapping import align
from source_cadenza import tokens_with_context
from source_assignment import assign
from repair_octave import written_index
from source_subbeams import discover
C=ROOT/'round20/first-inference/baseline/page-04';CACHE=ROOT/'round20/first-inference/page-04';OUT=ROOT/'round21';OUT.mkdir(exist_ok=True)
gray=cv2.imread(str(C/'source.png'),0);s=json.loads((CACHE/'augmented-segmentation.json').read_text());b=json.loads((CACHE/'beam-graph.json').read_text());g=json.loads((CACHE/'source-events.json').read_text());tt=json.loads((C/'tokens.json').read_text());notes,reject=align(ET.parse(C/'source.musicxml').getroot(),tt);assert not reject
assignments,_=assign(notes,s,g['octave_spans'],gray,2,{1:0},written_index)
contexts={c['token_index']:c for c in tokens_with_context(tt,s['staffs'])};rows=[]
for i,n in enumerate(notes):
    if n['measure']!=6:continue
    a=assignments.get(i);rows.append({'note_ordinal':i,'token_index':n['token']['token_index'],'pitch':[n['step'],n['alter'],n['octave']],'duration':n['duration'],'type':n['node'].findtext('type'),'dots':len(n['node'].findall('dot')),
      'staff':n['staff'],'voice':n['voice'],'onset':n['onset'],'chord':n['chord'],'point':n['token']['image_coordinates'],'head_id':None if a is None else a['head_id'],
      'source_center':None if a is None else a['head']['center'],'source_staff_index':contexts[n['token']['token_index']]['staff_index'],'model_position':n['token']['position']})
(OUT/'measure6-probe.json').write_text(json.dumps({'notes':rows},indent=2));xs=[r['point'][0]for r in rows];ys=[r['point'][1]for r in rows];box=[round(min(xs)-80),round(min(ys)-120),round(max(xs)+80),round(max(ys)+120)]
cv2.imwrite(str(OUT/'measure6-source.png'),gray[box[1]:box[3],box[0]:box[2]])
sub=discover(gray,b);(OUT/'subbeam-probes.json').write_text(json.dumps(sub,indent=2))
print('sourcebox',box)
print(json.dumps(rows,indent=2))
