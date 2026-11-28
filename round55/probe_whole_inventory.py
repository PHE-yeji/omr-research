"""Inventory all model whole notes and all wide source bodies on both pages."""
import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from score_mapping import align
from source_adjacent_whole import read
from octave_lines import staff_lines
manifest=json.loads((ROOT/'round54/cached-complete-schumann/manifest.json').read_text());out=[]
for row in manifest['pages']:
    case=Path(row['case']);stage=Path(row['candidate_before_complete_lane']).parent;seg=json.loads((stage/'augmented-segmentation.json').read_text());u=json.loads((stage/'beam-graph.json').read_text())['unit'];g=cv2.imread(str(case/'source.png'),0);base,reject=align(ET.parse(case/'source.musicxml').getroot(),json.loads((case/'tokens.json').read_text()));assert not reject;whole=[]
    for i,n in enumerate(base):
        if n['node'].findtext('type')!='whole':continue
        point=n['token']['image_coordinates'];nearest=sorted([(float(np.hypot(*(np.array(h['center'])-point))),j,h)for j,h in enumerate(seg['heads'])],key=lambda x:x[0])[:3];whole.append({'baseline_ordinal':i,'identity':{k:v for k,v in n.items()if k not in ['node','token']},'token':n['token'],'nearby_heads':[{'head_id':j,'head':h,'distance':d,'pair':read(g,h,u)}for d,j,h in nearest]})
        x,y=point;cv2.imwrite(str(ROOT/f'round55/page{row["page"]}-whole-{i}.png'),g[max(0,round(y-4*u)):round(y+4*u),max(0,round(x-5*u)):round(x+5*u)])
    wide=[]
    for j,h in enumerate(seg['heads']):
        w,hh=h['size']
        if not 1.7*u<w<4*u or not .5*u<hh<1.4*u:continue
        proof=read(g,h,u);wide.append({'head_id':j,'head':h,'pair':proof})
    out.append({'page':row['page'],'case':str(case),'stage':str(stage),'unit':u,'whole':whole,'wide':wide})
(ROOT/'round55/whole-inventory-v1.json').write_text(json.dumps(out,indent=2));print(json.dumps([{'page':r['page'],'whole':[{'ordinal':n['baseline_ordinal'],'measure':n['identity']['measure'],'pitch':n['identity']['step']+str(n['identity']['octave']),'nearby':[(h['head_id'],h['head']['size'],bool(h['pair']))for h in n['nearby_heads']]}for n in r['whole']],'wide':[(h['head_id'],h['head']['center'],bool(h['pair']))for h in r['wide']]}for r in out],indent=2))
