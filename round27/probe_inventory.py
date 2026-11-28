"""Inspect independent beam values, recovered head glyph and small flag scale."""
import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT/'accidental-cnn')]
from source_continuous_stacks import read as rails
from sloped_stacks import read as stack
from source_flag_values import read as flag
from source_polyphonic_clock import read_value
from ledger_pitch import read as ledger
from glyph_reader import GlyphReader
C=ROOT/'round20/first-inference/baseline/page-04';G=ROOT/'round27/geometry-v1';s=json.loads((G/'segmentation.json').read_text());b=json.loads((G/'beams.json').read_text());g=cv2.imread(str(C/'source.png'),0);u=b['unit'];rows=[]
for beam in b['beams']:
    if not any(420<h['head_center'][0]<960 and 480<h['head_center'][1]<940 for a in beam['attacks']for h in a['heads']):continue
    proof=rails(g,beam,u);aa=[]
    for a in beam['attacks']:
        aa.append({'stem_x':a['stem_x'],'heads':a['head_ids'],'levels':stack(g,a['stem_x'],beam['slope']*a['stem_x']+beam['intercept'],beam['slope'],u)})
    rows.append({'id':beam['id'],'proof':proof,'attacks':aa})
h=s['heads'][186];flags=[]
for scale in [.65,.675,.7,.75,.8,1]:
    flags.append({'scale':scale,'read':flag(g,h,s['staffs'][0],u*scale,True)})
h=s['heads'][194];prev=s['heads'][201];boundary=prev['center'][0]+prev['size'][0]/2+.1*u;glyph=GlyphReader(ROOT/'accidental-cnn/experiment3/model.pt').read(g,[h],u,{0:boundary})[0];outside=[{'head_id':i,'value':read_value(g,s['heads'][i],s['staffs'][0],u)}for i in [186,200]]
result={'beams':rows,'small_flag':flags,'recovered_head':{'head_id':194,'head':h,'geometry':ledger(h,s['staffs'][0],('G',2,0),g),'glyph':glyph,'glyph_left_boundary':boundary},'unbeamed':outside};(ROOT/'round27/inventory-probe.json').write_text(json.dumps(result,indent=2));print(json.dumps({'beams':[(r['id'],None if r['proof']is None else r['proof']['count'],[(a['heads'],a['levels']['count'])for a in r['attacks']])for r in rows],'small_flags':[(r['scale'],None if r['read']is None else(r['read']['accepted'],r['read']['level'],r['read']['margin']))for r in flags],'recovered_glyph':glyph,'unbeamed':outside},indent=2))
