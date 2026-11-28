import json,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round40';sys.path[:0]=[str(OUT),str(ROOT/'rhythm')]
from source_mixed_lobes import fit,augment
load=lambda p:json.loads(Path(p).read_text());run=ROOT/'round39/entrypoint-final';case=run/'baseline/page-02';folder=run/'page-02';g=cv2.imread(str(case/'source.png'),0);seg=load(folder/'augmented-segmentation.json');u=load(folder/'beam-graph.json')['unit']
r=fit(g,seg['heads'][258],seg['staffs'][1],u);print(json.dumps(r,indent=2));(OUT/'fit.json').write_text(json.dumps(r,indent=2));new=augment(g,seg,u);(OUT/'segmentation.json').write_text(json.dumps(new,indent=2));print('proposals',json.dumps(new['mixed_hollow_filled_evidence'],indent=2))
