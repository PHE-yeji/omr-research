"""Source-only alternate physical-staff candidates for unassigned notes.

An exploratory inventory, not an authorized rewrite or a reference-based fix.
"""
import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round37';OUT.mkdir(exist_ok=True);sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'rhythm'),str(ROOT/'round36')]
from score_mapping import align
from source_assignment import assign
from repair_octave import written_index
from ledger_pitch import read as ledger
from octave_lines import staff_lines
from source_alternating_clock import value
run=ROOT/'round34/unseen-new-work/first-inference';case=run/'baseline/page-04';folder=run/'page-04';gray=cv2.imread(str(case/'source.png'),0);seg=json.loads((folder/'augmented-segmentation.json').read_text());u=json.loads((folder/'beam-graph.json').read_text())['unit'];notes,reject=align(ET.parse(case/'source.musicxml').getroot(),json.loads((case/'tokens.json').read_text()));assert not reject;assigned,_=assign(notes,seg,[],gray,2,{1:0},written_index);owned={a['head_id']for a in assigned.values()};rows=[];clefs={'1':('G',2,0),'2':('F',4,0)}
for i,n in enumerate(notes):
    if i in assigned:continue
    point=n['token'].get('image_coordinates')
    if not point:continue
    x,y=point;options=[];midpoints=[(sum(float(np.mean(staff_lines(seg['staffs'][k],x)))for k in [si,si+1])/2,si)for si in range(0,len(seg['staffs'])-1,2)];pair=min(midpoints,key=lambda z:abs(z[0]-y))[1]
    for si in [pair,pair+1]:
        staff=str(si%2+1);ys=staff_lines(seg['staffs'][si],x)
        for hid,h in enumerate(seg['heads']):
            hx,hy=h['center']
            if hid in owned or abs(hx-x)>2*u or not ys[0]-4*u<hy<ys[-1]+4*u:continue
            geo=ledger(h,seg['staffs'][si],clefs[staff],gray)
            if geo is None or geo['residual']>.3 or geo['index']!=n['octave']*7+'CDEFGAB'.index(n['step']):continue
            vv=value(gray,h,seg['staffs'][si],u)
            if vv is None:continue
            options.append({'head_id':hid,'head':h,'staff_index':si,'physical_staff':staff,'geometry':geo,'value':vv,'dx_spaces':abs(hx-x)/u,'dy_spaces':abs(hy-y)/u})
    rows.append({'ordinal':i,'source_token':n['token'],'model':{k:n[k]for k in ['staff','voice','measure','step','alter','octave','onset','duration']},'options':options})
(OUT/'staff-candidates.json').write_text(json.dumps({'rows':rows,'reference_used':False,'not_applied':True,'assumed_clefs_for_probe_only':clefs},indent=2));print(json.dumps(rows,indent=2))
