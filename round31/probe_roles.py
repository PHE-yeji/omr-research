import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_assignment import assign
from score_mapping import align
from repair_octave import written_index
from ledger_pitch import read as ledger
from source_polyphonic_clock import read_value
from source_clock import head_ink
import cv2
RUN=ROOT/'round29/unseen-op55no2/first-inference';CASE=RUN/'baseline/page-05';load=lambda p:json.loads(p.read_text());p=load(RUN/'page-05/source-attack-clock-plan.json');seg=p['local_chord_segmentation'];u=p['local_beams']['unit'];gray=cv2.imread(str(CASE/'source.png'),0);spans=load(RUN/'page-05/source-events.json')['octave_spans'];notes,_=align(ET.parse(CASE/'source.musicxml').getroot(),load(CASE/'tokens.json'));assigned,_=assign(notes,seg,spans,gray,2,{1:0},written_index);rows=[]
for hid,h in enumerate(seg['heads']):
    x,y=h['center']
    if not 1300<x<1470 or not 440<y<940:continue
    si=0 if y<700 else 1;clef=('G',2,0)if si==0 else('F',4,0);geo=ledger(h,seg['staffs'][si],clef,gray);v=read_value(gray,h,seg['staffs'][si],u);owners=[i for i,a in assigned.items()if a['head_id']==hid]
    rows.append({'head_id':hid,'head':h,'geometry':geo,'ink':head_ink(gray,{'head':h},u),'owners':owners,'value':v})
(ROOT/'round31/role-probe.json').write_text(json.dumps(rows,indent=2));print(json.dumps([{'h':r['head_id'],'xy':r['head']['center'],'size':r['head']['size'],'geo':None if r['geometry']is None else[r['geometry']['index'],r['geometry']['residual']],'owners':r['owners'],'stem':None if r['value']is None else r['value']['stem'],'type':None if r['value']is None else r['value']['type']}for r in rows],indent=2))
