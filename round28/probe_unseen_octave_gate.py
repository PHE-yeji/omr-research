"""Diagnose actual blocked octave publication; never alter frozen first output."""
import json,sys
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'rhythm')]
from source_clock import head_ink
from octave_lines import staff_lines
from ledger_pitch import read as ledger
from source_backbone_values import stem
C=ROOT/'round28/unseen-op62/first-inference/baseline/page-06';OUT=ROOT/'round28/unseen-octave-probe';OUT.mkdir(exist_ok=True);s=json.loads((C/'segmentation.json').read_text());a=json.loads((C/'candidate.octave-audit.json').read_text());g=cv2.imread(str(C/'source.png'),0);rows=[]
for un in a['unassigned_span_heads']:
    hid=un['head_id'];h=s['heads'][hid];span=a['spans'][un['span_index']];u=span['unit'];x,y=h['center'];box=[round(x-2*u),round(y-3*u),round(x+2*u),round(y+3*u)];cv2.imwrite(str(OUT/f'head-{hid}.png'),cv2.resize(g[box[1]:box[3],box[0]:box[2]],None,fx=3,fy=3,interpolation=cv2.INTER_NEAREST));si=span['staff_index'];rows.append({'head_id':hid,'head':h,'source_box':box,'head_ink':head_ink(g,{'head':h},u),'staff_lines':staff_lines(s['staffs'][si],x),'ledger':ledger(h,s['staffs'][si],('G',2,0),g),'up_stem':stem(g,h,u,True),'down_stem':stem(g,h,u,False),'nearest_assigned_heads':sorted([{'id':r['head_id'],'center':r['head_center'],'distance':float(np.linalg.norm(np.array(r['head_center'])-np.array(h['center'])))}for r in a['source_assignments']],key=lambda r:r['distance'])[:3]})
(OUT/'results.json').write_text(json.dumps(rows,indent=2));print(json.dumps(rows,indent=2))
