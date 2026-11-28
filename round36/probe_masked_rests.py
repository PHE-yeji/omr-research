import json,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round36'));from overlapped_rest import read
run=ROOT/'round34/unseen-new-work/first-inference';gray=cv2.imread(str(run/'baseline/page-01/source.png'),0);tt=json.loads((run/'baseline/page-01/tokens.json').read_text())[0];notes=json.loads((ROOT/'round36/source-values.json').read_text());u=json.loads((ROOT/'round36/source-clock-inventory.json').read_text())['unit'];rows=[]
for token in [459,469,490,500]:
    t=tt[token];mi=15 if token<477 else 17;proved=[{'head':r['head'],'stem':r['source_value']['stem']}for r in notes if r['measure']==mi and r['source_value']]
    result=read(gray,t['image_coordinates'],u,proved);rows.append({'token':token,'token_rhythm':t['rhythm'],'result':result})
(ROOT/'round36/masked-rest-probe.json').write_text(json.dumps(rows,indent=2));print(json.dumps([{**r,'result':{k:v for k,v in r['result'].items()if k not in ['all_classes','other_note_masks']}}for r in rows],indent=2))
