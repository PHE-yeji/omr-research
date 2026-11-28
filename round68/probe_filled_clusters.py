import json
import sys
from pathlib import Path

import cv2

R=Path(__file__).resolve().parents[1];O=R/'round68';sys.path[:0]=[str(O),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_filled_chord_clusters import read
case=R/'round67/unseen-op48no1/first-inference/baseline/page-05';stage=R/'round67/unseen-op48no1/first-inference/page-05/page-05';load=lambda p:json.loads(Path(p).read_text());g=cv2.imread(str(case/'source.png'),0);seg=load(stage/'augmented-segmentation.json');u=load(stage/'beam-graph.json')['unit'];rows=[]
for hid in [170,183]:
 proof=read(g,seg['heads'][hid],seg['staffs'][5],u);rows.append({'head_id':hid,'proof':proof})
(O/'filled-cluster-probe-v1.json').write_text(json.dumps(rows,indent=2));print(json.dumps([{'head_id':q['head_id'],'accepted':q['proof']['accepted'],'reason':q['proof'].get('reason'),'bodies':[b['head']for b in q['proof'].get('bodies',[])]}for q in rows],indent=2))
