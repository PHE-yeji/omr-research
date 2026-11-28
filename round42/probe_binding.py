import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round42';sys.path[:0]=[str(OUT),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_typed_assignment import bind
from source_assignment import assign
from source_clef_context import build,at
from repair_octave import written_index
from score_mapping import align
from source_joined_values import read
load=lambda p:json.loads(Path(p).read_text());run=ROOT/'round41/entrypoint-final';case=run/'baseline/page-03';folder=run/'page-03';seg=load(folder/'augmented-segmentation.json');u=load(folder/'beam-graph.json')['unit'];g=cv2.imread(str(case/'source.png'),0);tt=load(case/'tokens.json');nn,_=align(ET.parse(case/'source.musicxml').getroot(),tt);old,contexts=assign(nn,seg,[],g,2,{1:0},written_index);cc=build(g,seg,tt);aa,proof=bind(nn,seg,g,u,written_index,cc)
for i in [191,193,207]:
    n={k:v for k,v in nn[i].items()if k!='node'};print(i,json.dumps({'note':n,'context':contexts.get(i),'assignment':aa.get(i),'clef_at':at(cc,old[193]['staff_index'],old[193]['head']['center'][0])},indent=2))
print('proofs',json.dumps(proof,indent=2));h=old[207]['head'];si=old[207]['staff_index'];print('joined_quarter',json.dumps(read(g,h,seg['staffs'][si],u),indent=2));(OUT/'clef-context.json').write_text(json.dumps(cc,indent=2))
