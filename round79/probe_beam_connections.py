"""Measure original ink rails between the restored note and source neighbors."""
import json
import sys
from pathlib import Path
import cv2
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_backbone_values import read as value
from beam_graph import physical_line
load=lambda p:json.loads(p.read_text(encoding='utf-8'))
results=[]
for page in load(ROOT/'round79/music-recovery-v1/results.json')['pages']:
    if not page['source_note_insertions']:continue
    folder=f"{page['work']}/page-{page['page']:02}";audit=load(ROOT/'round79/music-recovery-v1'/folder/'audit.json')
    own=load(ROOT/'round73/source-provenance-v1'/folder/'provenance.json')['notes']
    seg=load(ROOT/'round72/homr-first-v1'/folder/'segmentation.json')
    gray=cv2.imread(str(ROOT/'round72/pages'/folder/'source.png'),0);ink=(gray<130).astype(np.uint8)*255
    for r in audit['insertions']:
        p=r['proposal'];u=p['unit'];staff=seg['staffs'][p['physical_staff']];ns=p['source_value']['stem'];up=ns['direction']=='up'
        ownstaff=[n for n in own if n.get('proof')and n['proof'].get('source_box')and n['proof']['source_staff_index']==p['owning_source_staff']and n['part']==p['part']and n['measure']==p['measure']and n['voice']==p['voice']]
        xpos=lambda n:(n['proof']['source_box'][0]+n['proof']['source_box'][2])/2
        targetx=p['independent_head']['center'][0]
        before=max((n for n in ownstaff if xpos(n)<targetx),key=xpos)
        after=min((n for n in ownstaff if xpos(n)>targetx),key=xpos)
        neighbors=[]
        for label,n in [('before',before),('after',after)]:
            q=n['proof']['source_box'];h={'center':[(q[0]+q[2])/2,(q[1]+q[3])/2],'size':[q[2]-q[0],q[3]-q[1]]};w=n['proof']['written_event']
            v=value(gray,h,staff,u,up,w['typ'],int(w['dots']));links=[]
            if v and v['stack']['count']:
                a=p['source_value']['stack']['strokes'];b=v['stack']['strokes']
                if not up:a=list(reversed(a));b=list(reversed(b))
                for level,(s,t)in enumerate(zip(a,b),1):
                    points=sorted([(ns['x'],s['y']),(v['stem']['x'],t['y'])])
                    rail=physical_line(ink,[*points[0],*points[1]],u)
                    if rail:links.append({'level':level,'source_rail':rail})
            neighbors.append({'side':label,'original_ordinal':n['note_ordinal_with_rests'],'source_value':v,'links':links})
        result={'work':page['work'],'page':page['page'],'new_ordinal':r['new_note_ordinal'],'proposal':p,'neighbors':neighbors}
        results.append(result);print(page['work'],page['page'],p['part'],p['measure'],[(n['side'],[r['level']for r in n['links']])for n in neighbors])
(ROOT/'round79/source-beam-connections-v1.json').write_text(json.dumps(results,indent=2))
