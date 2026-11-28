import json,sys
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round38';OUT.mkdir(exist_ok=True);sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_backbone_values import stem,read as bare_value
from source_flag_values import read as flag
from source_polyphonic_clock import WRITTEN
data=json.loads((ROOT/'round36/unrepaired-source-inventory.json').read_text());rows=[];run=ROOT/'round36/entrypoint-final'
for n in data:
    if n['value']is not None or n['head_assignment']is None:continue
    page=n['page'];folder=run/f'page-{page:02}';gray=cv2.imread(str(run/f'baseline/page-{page:02}/source.png'),0);seg=json.loads((folder/'augmented-segmentation.json').read_text());u=json.loads((folder/'beam-graph.json').read_text())['unit'];a=n['head_assignment'];h=a['head'];si=a['staff_index'];possibilities=[]
    for up in [True,False]:
        ss=stem(gray,h,u,up)
        if not ss:continue
        fp=flag(gray,h,seg['staffs'][si],u,up);values=[]
        for kind in WRITTEN:
            if kind=='128th':continue
            for dots in [0,1]:
                if r:=bare_value(gray,h,seg['staffs'][si],u,up,kind,dots):values.append({'type':kind,'dots':dots,'proof':r})
        possibilities.append({'up':up,'stem':ss,'flag':fp,'values':values})
    rows.append({'label':n['label'],'token':n['token'],'model':n['model'],'head':h,'staff_index':si,'possible_values':possibilities})
(OUT/'ambiguous-value-probe.json').write_text(json.dumps(rows,indent=2));print(json.dumps([{'label':r['label'],'token':r['token']['token_index'],'modeltype':r['token']['rhythm'],'possible':[{**{k:v for k,v in p.items()if k in ['up','stem']},'flag':None if p['flag']is None else {k:v for k,v in p['flag'].items()if k not in ['scores']},'bare':[(v['type'],v['dots'])for v in p['values']]}for p in r['possible_values']]}for r in rows],indent=2))
