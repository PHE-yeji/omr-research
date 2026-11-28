"""Actual new-page note/geometry diagnosis; evaluation remains separate."""
import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from score_mapping import align
from source_assignment import assign
from source_cadenza import tokens_with_context
from repair_octave import written_index
from ledger_pitch import read as ledger
C=ROOT/'round20/first-inference/baseline/page-04';CACHE=ROOT/'round20/first-inference/page-04';OUT=ROOT/'round22';OUT.mkdir(exist_ok=True)
gray=cv2.imread(str(C/'source.png'),0);s=json.loads((CACHE/'augmented-segmentation.json').read_text());b=json.loads((CACHE/'beam-graph.json').read_text());g=json.loads((CACHE/'source-events.json').read_text());tt=json.loads((C/'tokens.json').read_text());notes,reject=align(ET.parse(C/'source.musicxml').getroot(),tt);assert not reject
assigned,_=assign(notes,s,g['octave_spans'],gray,2,{1:0},written_index);contexts={c['token_index']:c for c in tokens_with_context(tt,s['staffs'])};rows=[]
for i,n in enumerate(notes):
    if n['measure']!=7:continue
    a=assigned.get(i);ctx=contexts[n['token']['token_index']];row={'note_ordinal':i,'token_index':n['token']['token_index'],'pitch':[n['step'],n['alter'],n['octave']],'onset':n['onset'],'duration':n['duration'],'type':n['node'].findtext('type'),'grace':n['grace'],'chord':n['chord'],'staff':n['staff'],'voice':n['voice'],'position':n['token']['position'],'point':n['token']['image_coordinates'],'head_id':None if a is None else a['head_id'],'center':None if a is None else a['head']['center'],'staff_index':ctx['staff_index'],'clef':n['clef']}
    if a:row['ledger']=ledger(a['head'],s['staffs'][a['staff_index']],n['clef'],gray)
    rows.append(row);print(row['note_ordinal'],row['token_index'],row['pitch'],row['onset'],row['duration'],'s'+row['staff'],'v'+row['voice'],row['position'],'head',row['head_id'],row['center'],'point',row['point'])
xs=[r['point'][0]for r in rows];ys=[r['point'][1]for r in rows];box=[max(0,round(min(xs)-100)),max(0,round(min(ys)-160)),min(gray.shape[1],round(max(xs)+100)),min(gray.shape[0],round(max(ys)+130))];cv2.imwrite(str(OUT/'measure7-source.png'),gray[box[1]:box[3],box[0]:box[2]]);(OUT/'measure7-probe.json').write_text(json.dumps({'box':box,'notes':rows},indent=2));print('box',box)
heads=[]
for hi,h in enumerate(s['heads']):
    x,y=h['center']
    if box[0]<x<box[2]and box[1]<y<box[3]:heads.append({'id':hi,**h})
(OUT/'measure7-heads.json').write_text(json.dumps(heads,indent=2))
