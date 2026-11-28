"""Actual source note/clef/value evidence for local detector proposals."""
import json
import sys
from pathlib import Path
import cv2
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'round74'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_backbone_values import read as value
from source_actual_line_clef import read as clef
from source_consensus_ruler_pitch import read as pitch
from octave_lines import staff_lines
load=lambda p:json.loads(p.read_text(encoding='utf-8'))
rows=load(ROOT/'round79/crop-detector-v1/results.json');results=[]
for r in rows:
    if not any(v['hits']for v in r['views']):continue
    x,y=r['source_head']['center'];u=r['source_unit'];folder=f"{r['work']}/page-{r['page']:02}"
    gray=cv2.imread(str(ROOT/'round72/pages'/folder/'source.png'),0)
    seg=load(ROOT/'round72/homr-first-v1'/folder/'segmentation.json');staff=seg['staffs'][r['approximate_physical_staff']]
    layout=load(ROOT/'round73/copisteria-first-v1'/folder/'layout.json')
    si=min(range(len(layout['staves'])),key=lambda i:abs((layout['staves'][i]['y0']+layout['staves'][i]['y1'])/2-np.mean(staff_lines(staff,x))))
    clefs=[s for s in layout['syms']if s.get('staff')==si and s['cls'].startswith('clef_')and s['box'][0]<x]
    proofs=[]
    for c in clefs:
        b=c['box'];proofs.append(clef(gray,staff,[(b[0]+b[2])/2,(b[1]+b[3])/2]))
    cp=proofs[-1]if proofs else None
    pp=pitch(gray,r['source_head'],staff,(cp['sign'],cp['line'],cp['octave_change']),cp['unit'])if cp and cp.get('accepted')else None
    vs=[]
    for typ in ['quarter','eighth','16th']:
        for up in [True,False]:
            v=value(gray,r['source_head'],staff,u,up,typ,0)
            if v:vs.append(v)
    tokens=[t for voice in load(ROOT/'round72/homr-first-v1'/folder/'tokens.json')for t in voice if t.get('image_coordinates')and np.linalg.norm(np.asarray(t['image_coordinates'])-[x,y])<u]
    result={'index':r['review_index'],'work':r['work'],'page':r['page'],'clefs':proofs,'pitch':pp,'values':vs,'tokens':tokens}
    results.append(result)
    print(result['index'],r['work'],r['page'],'clef',[(c.get('accepted'),c.get('sign'),c.get('line'))for c in proofs],
        'pitch',None if not pp else 'CDEFGAB'[pp['index']%7]+str(pp['index']//7),'values',[v['type']for v in vs],
        'tokens',[(t.get('pitch'),t.get('rhythm'),t.get('lift'))for t in tokens])
(ROOT/'round79/source-values-v1.json').write_text(json.dumps(results,indent=2))
