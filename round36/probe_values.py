import json,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_polyphonic_clock import read_value
from source_backbone_values import stem
from source_clock import head_ink
source=ROOT/'round36/source-clock-inventory.json';data=json.loads(source.read_text());run=ROOT/'round34/unseen-new-work/first-inference';gray=cv2.imread(str(run/'baseline/page-01/source.png'),0);seg=json.loads((run/'page-01/augmented-segmentation.json').read_text());u=data['unit'];rows=[]
for r in data['rows']:
    for n in r['assigned_notes']:
        a=n['head'];v=None
        if a:v=read_value(gray,a['head'],seg['staffs'][a['staff_index']],u)
        rows.append({'measure':n['measure'],'token':n['token']['token_index'],'rhythm':n['token']['rhythm'],'pitch':[n['step'],n['octave']],'model_staff':n['staff'],'model_voice':n['voice'],'head_id':a['head_id']if a else None,'head':a['head']if a else None,'ambiguous':a.get('assignment_ambiguous')if a else None,'conflict':a.get('reading_order_conflict')if a else None,'source_value':v,'token_xy':n['token'].get('image_coordinates'),'staff_index':a['staff_index']if a else None})
(ROOT/'round36/source-values.json').write_text(json.dumps(rows,indent=2));print(json.dumps([{**r,'source_value':{k:v for k,v in r['source_value'].items()if k in ['type','up','beam_level','dots','stem']}if r['source_value']else None}for r in rows],indent=2))
