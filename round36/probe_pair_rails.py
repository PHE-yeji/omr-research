import json,sys
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round36'),str(ROOT/'rhythm')]
from source_alternating_clock import coupled_rails
from beam_graph import physical_line
from source_continuous_stacks import read as rails
run=ROOT/'round34/unseen-new-work/first-inference';gray=cv2.imread(str(run/'baseline/page-01/source.png'),0);u=json.loads((ROOT/'round36/source-clock-inventory.json').read_text())['unit'];records=json.loads((ROOT/'round36/source-values.json').read_text());rows=[]
for mi in [15,17]:
    fast=[{'ordinal':r['token'],'token_index':r['token'],'x':r['head']['center'][0],'head':r['head'],'head_id':r['head_id'],'staff_index':r['staff_index'],'value':r['source_value']}for r in records if r['measure']==mi and r['source_value']and r['source_value']['beam_level']==2];proof,covered=coupled_rails(gray,fast,u);details=[]
    for si in sorted({r['staff_index']for r in fast}):
        rr=sorted([r for r in fast if r['staff_index']==si],key=lambda r:r['x'])
        for a,b in zip(rr,rr[1:]):
            sa,sb=a['value']['stem'],b['value']['stem'];p=physical_line((gray<130).astype('uint8')*255,[sa['x'],sa['free_y'],sb['x'],sb['free_y']],u);q=None
            if p:
                beam={**p,'attacks':[{'stem_x':r['value']['stem']['x'],'head_ids':[r['head_id']],'heads':[{'head_id':r['head_id'],'head_center':r['head']['center'],'stem_x':r['value']['stem']['x'],'stem_direction':r['value']['stem']['direction']}]}for r in [a,b]]};q=rails(gray,beam,u)
            details.append({'tokens':[a['token_index'],b['token_index']],'stems':[sa,sb],'actual_line':p,'stack':q})
    rows.append({'measure':mi,'missing':[r['token_index']for r in fast if r['ordinal']not in covered],'proofs':proof,'pairs':details})
(ROOT/'round36/pair-rail-probe.json').write_text(json.dumps(rows,indent=2));print(json.dumps([{'measure':r['measure'],'missing':r['missing'],'pairs':[{'tokens':p['tokens'],'line':p['actual_line']is not None,'count':None if p['stack']is None else p['stack']['count']}for p in r['pairs']]}for r in rows],indent=2))
