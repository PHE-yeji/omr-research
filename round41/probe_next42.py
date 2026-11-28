"""Diagnose both real shared roles and unread bass value; never edit candidate."""
import json,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round41';sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_quantized_clock import value
from source_quantized_values import stem as pixel_stem
from source_backbone_values import stem
from source_contested_support import roles
load=lambda p:json.loads(Path(p).read_text());run=ROOT/'round40/entrypoint-final';g=cv2.imread(str(run/'baseline/page-03/source.png'),0);seg=load(run/'page-03/augmented-segmentation.json');u=load(run/'page-03/beam-graph.json')['unit'];old=load(ROOT/'round40/next-source-inventory.json');target=next(p for p in old if p['label']==42);rows=[]
for r in target['rows']:
    a=r['assignment']
    if a is None:rows.append({'ordinal':r['ordinal'],'unassigned':True,'token':r['token'],'model':r['model']});continue
    h=a['head'];staff=seg['staffs'][a['staff_index']];v=value(g,h,staff,u);p=roles(g,h,staff,u);row={'ordinal':r['ordinal'],'head_id':a['head_id'],'head':h,'model':r['model'],'source_roles':p,'new_unique_value':v}
    if v is None:row['stems']=[{'up':up,'ordinary':stem(g,h,u,up),'pixel_boundary':pixel_stem(g,h,u,up)}for up in [True,False]]
    rows.append(row)
(OUT/'next-source42-typed-roles.json').write_text(json.dumps({'rows':rows,'candidate_not_modified':True},indent=2));print(json.dumps([{'ordinal':r['ordinal'],'head':r.get('head_id'),'types':[v['type']for v in r.get('source_roles',[])],'unique_type':None if not r.get('new_unique_value')else r['new_unique_value']['type'],'stems':r.get('stems')}for r in rows if not r.get('new_unique_value')],indent=2))
