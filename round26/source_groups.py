"""Describe physical beam/head/value evidence without any reference score."""
import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_continuous_stacks import read as rails
from sloped_stacks import read as stack
from source_backbone_values import read as value,stem
from source_flag_values import read as flag
from ledger_pitch import read as ledger
from octave_lines import staff_lines
from source_cadenza import tokens_with_context
from cue_beam_evidence import read as cue
C=ROOT/'round20/first-inference/baseline/page-04';CACHE=ROOT/'round20/first-inference/page-04';gray=cv2.imread(str(C/'source.png'),0);s=json.loads((CACHE/'augmented-segmentation.json').read_text());b=json.loads((CACHE/'beam-graph.json').read_text());u=b['unit'];rows=[]
for measure in [1,5]:
    probe=json.loads((ROOT/f'round26/measure{measure}-probe.json').read_text());x1,y1,x2,y2=probe['box'];heads=[(i,h)for i,h in enumerate(s['heads'])if x1<h['center'][0]<x2 and y1<h['center'][1]<y2];ids={i for i,h in heads};groups=[]
    for beam in b['beams']:
        if not any(i in ids for a in beam['attacks']for i in a['head_ids']):continue
        proof=rails(gray,beam,u);aa=[]
        for a in beam['attacks']:
            aa.append({'stem_x':a['stem_x'],'heads':a['heads'],'stack':stack(gray,a['stem_x'],beam['slope']*a['stem_x']+beam['intercept'],beam['slope'],u)})
        groups.append({'id':beam['id'],'rail_proof':proof,'slope':beam['slope'],'intercept':beam['intercept'],'attacks':aa})
    hh=[]
    for i,h in heads:
        x,y=h['center'];si=min(range(len(s['staffs'])),key=lambda j:abs(sum(staff_lines(s['staffs'][j],x))/5-y));st=s['staffs'][si];clef=('G',2,0)if si%2==0 else('F',4,0)
        row={'head_id':i,'head':h,'staff_index':si,'geometry':ledger(h,st,clef,gray),'up_stem':stem(gray,h,u,True),'down_stem':stem(gray,h,u,False)}
        for direction,up in [('up',True),('down',False)]:
            row[direction+'_quarter']=value(gray,h,st,u,up,'quarter',0);row[direction+'_eighth']=value(gray,h,st,u,up,'eighth',0);row[direction+'_flag']=flag(gray,h,st,u,up)
        hh.append(row)
    rows.append({'measure':measure,'groups':groups,'heads':hh})
(ROOT/'round26/source-group-evidence.json').write_text(json.dumps({'unit':u,'rows':rows},indent=2));print(json.dumps([{'measure':r['measure'],'groups':[{'id':g['id'],'rail_count':None if g['rail_proof']is None else g['rail_proof']['count'],'attacks':[[h['head_id']for h in a['heads']]for a in g['attacks']]}for g in r['groups']],'heads':[{'id':h['head_id'],'center':h['head']['center'],'size':h['head']['size'],'staff':h['staff_index'],'pitch_index':None if h['geometry']is None else h['geometry']['index'],'up':h['up_stem'],'down':h['down_stem']}for h in r['heads']]}for r in rows],indent=2))
