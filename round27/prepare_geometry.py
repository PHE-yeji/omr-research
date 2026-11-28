"""Fresh local chord-lobe geometry, derived only from actual source pixels."""
import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_chord_lobes import augment
from beam_graph import detect
from beam_groups import consolidate
from score_mapping import align
from source_assignment import assign
from repair_octave import written_index
C=ROOT/'round20/first-inference/baseline/page-04';CACHE=ROOT/'round20/first-inference/page-04';OUT=ROOT/'round27/geometry-v1';OUT.mkdir(exist_ok=True)
g=cv2.imread(str(C/'source.png'),0);s=json.loads((CACHE/'augmented-segmentation.json').read_text());b=json.loads((CACHE/'beam-graph.json').read_text());seg=augment(g,s,b['unit']);beams=consolidate(g,detect(g,seg));sp=json.loads((CACHE/'source-events.json').read_text())['octave_spans'];nn,reject=align(ET.parse(C/'source.musicxml').getroot(),json.loads((C/'tokens.json').read_text()));assert not reject;aa,_=assign(nn,seg,sp,g,2,{1:0},written_index)
(OUT/'segmentation.json').write_text(json.dumps(seg,indent=2));(OUT/'beams.json').write_text(json.dumps(beams,indent=2));rows=[{'ordinal':i,'token':n['token']['token_index'],'pitch':[n['step'],n['alter'],n['octave']],'head':aa.get(i)}for i,n in enumerate(nn)if n['measure']==1];(OUT/'assignments.json').write_text(json.dumps(rows,indent=2));print(json.dumps({'lobe_proposals':seg['chord_lobe_recovery'],'first_measure':[{'ordinal':r['ordinal'],'pitch':r['pitch'],'head_id':None if r['head']is None else r['head']['head_id'],'center':None if r['head']is None else r['head']['head']['center']}for r in rows]},indent=2))
