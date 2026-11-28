import json,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round42';sys.path[:0]=[str(OUT),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_hollow_centres import refine
from source_mixed_lobes import fit
from ledger_pitch import read
load=lambda p:json.loads(Path(p).read_text());run=ROOT/'round41/entrypoint-final';folder=run/'page-03';g=cv2.imread(str(run/'baseline/page-03/source.png'),0);seg=load(folder/'augmented-segmentation.json');u=load(folder/'beam-graph.json')['unit'];r=fit(g,seg['heads'][200],seg['staffs'][4],u);print(json.dumps(r,indent=2));new=refine(g,seg,u);(OUT/'refined-segmentation.json').write_text(json.dumps(new,indent=2));print('refinements',json.dumps(new['hollow_seed_refinements'],indent=2));print('geometry',json.dumps(read(new['heads'][200],new['staffs'][4],('F',4,0),g),indent=2))
