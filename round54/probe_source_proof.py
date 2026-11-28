import json,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round54'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_open_tie_curve import read
from source_ledger_head_shapes import read as shapes
from source_small_clef_context import build,at
from source_legacy_header_key import read as header_key
from ledger_pitch import read as ledger
from octave_lines import staff_lines
from source_legacy_glyph_ownership import read as signs
p=json.loads((ROOT/'round54/boundary-probe.json').read_text())[-1]['candidates'][0];manifest=json.loads((ROOT/'round53/cached-complete-mendelssohn-v2/manifest.json').read_text());out=[]
for side,page in [('start',manifest['pages'][2]),('stop',manifest['pages'][3])]:
    case=Path(page['case']);g=cv2.imread(str(case/'source.png'),0);seg=json.loads((case/'segmentation.json').read_text());tt=json.loads((case/'tokens.json').read_text());a=p[side+'_source_assignment'];staff=seg['staffs'][a['staff_index']];head=a['head'];ys=staff_lines(staff,head['center'][0]);u=(ys[-1]-ys[0])/4;context=build(g,seg,tt);cp=at(context,a['staff_index'],head['center'][0]);geo=None if cp is None else ledger(head,staff,cp[0],g);header=[r for r in context['by_staff'][a['staff_index']]if r['accepted']and r['source_x']<min(pt['source_lines'][0][0]for pt in staff['points'])+6*u];key=header_key(g,staff,header[0],seg['heads'],u)if len(header)==1 else None;r={'side':side,'curve':read(g,head,staff,u,side),'shape':shapes(g,head,staff,u),'geometry':geo,'clef':cp,'key':key};out.append(r)
(ROOT/'round54/source-proof-v1.json').write_text(json.dumps(out,indent=2));print(json.dumps([{'side':r['side'],'curve_accepted':r['curve']['accepted'],'shape':[{k:v for k,v in s.items()if k in ['kind','accepted','iou','kind_margin']}for s in r['shape']],'geo':r['geometry'],'key':None if r['key']is None else r['key']['fifths']}for r in out],indent=2))
