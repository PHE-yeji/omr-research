"""Diagnose remaining source positions with unchanged generic body readers."""
import json
import sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'round68'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_filled_chord_clusters import read as cluster
from source_consensus_staff_shapes import read as shapes
load=lambda p:json.loads(p.read_text(encoding='utf-8'))
rows=load(ROOT/'round79/strong-source-review-v1/classification.json')['reviews'];results=[]
for r in rows:
    if r['source_review']!='actual_note_ink_requires_further_pitch_voice_or_chord_ownership_review' or r['review_index']==26:continue
    folder=f"{r['work']}/page-{r['page']:02}";gray=cv2.imread(str(ROOT/'round72/pages'/folder/'source.png'),0)
    seg=load(ROOT/'round72/homr-first-v1'/folder/'segmentation.json');st=seg['staffs'][r['approximate_physical_staff']];h=r['source_head'];u=r['source_unit']
    shape=shapes(gray,h,st,u);cl=cluster(gray,h,st,u)
    item={'review_index':r['review_index'],'work':r['work'],'page':r['page'],'shapes':shape,'cluster':cl};results.append(item)
    print(r['review_index'],r['work'],r['page'],'size/u',[v/u for v in h['size']],[(s['kind'],round(s['iou'],3),s['accepted'],s['center'])for s in shape],cl['accepted'],cl.get('reason'),flush=True)
(ROOT/'round80/remaining-source-shapes-v1.json').write_text(json.dumps(results,indent=2))
