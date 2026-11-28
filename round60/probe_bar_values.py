import json,sys
from pathlib import Path
import cv2,numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round60'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_consensus_staff_shapes import read as shapes
from source_consensus_mixed_bodies import read as mixed
from source_consensus_preserved_grace import read as grace
from source_stem_role_values import read as values
from source_backbone_values import stem
from source_fast_flags import read as flag
from source_backbone_values import read as bare
from source_shared_clock import source_dots
from octave_lines import staff_lines
OUT=ROOT/'round60';m=json.loads((ROOT/'round59/actual-complete-schumann-v2/manifest.json').read_text());r=m['pages'][0];stage=Path(r['candidate_before_complete_lane']).parent;case=Path(r['case']);seg=json.loads((stage/'augmented-segmentation.json').read_text());u=json.loads((stage/'beam-graph.json').read_text())['unit'];g=cv2.imread(str(case/'source.png'),0);rows=[]
for hid in[174,180,181,182,188,191,212]:
 h=seg['heads'][hid];x,y=h['center'];si=min([2,3],key=lambda si:abs(np.mean(staff_lines(seg['staffs'][si],x))-y));staff=seg['staffs'][si];q={'head_id':hid,'head':h,'staff_index':si,'shapes':shapes(g,h,staff,u),'mixed':mixed(g,h,staff,u),'grace':grace(g,h,staff,u),'values':values(g,h,staff,u),'flags':[flag(g,h,staff,u,up)for up in[True,False]],'source_dots':source_dots(g,h,u),'quarter_proofs':[bare(g,h,staff,u,up,'quarter',0)for up in[True,False]]};rows.append(q);Image.fromarray(g).crop((round(x-3*u),round(y-7*u),round(x+4*u),round(y+7*u))).save(OUT/f'value-source-h{hid}.png')
(OUT/'bar9-values-v1.json').write_text(json.dumps({'rows':rows,'reference_used':False},indent=2));print(json.dumps([{'head':r['head_id'],'shape':[(s['kind'],s['accepted'],s['center'])for s in r['shapes']],'mixed':r['mixed']is not None,'grace':r['grace']is not None,'values':[(v['type'],v['stem'])for v in r['values']],'flags':[(p['accepted'],p['level'],p['iou'])if p else None for p in r['flags']]}for r in rows],indent=2))
