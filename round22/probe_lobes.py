import json,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round22'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from chord_lobes import augment
from beam_graph import detect
from beam_groups import consolidate
C=ROOT/'round20/first-inference';OUT=ROOT/'round22/lobe-geometry';OUT.mkdir(exist_ok=True)
s=json.loads((C/'page-04/augmented-segmentation.json').read_text());b=json.loads((C/'page-04/beam-graph.json').read_text());gray=cv2.imread(str(C/'baseline/page-04/source.png'),0);new=augment(gray,s,b['unit']);(OUT/'segmentation.json').write_text(json.dumps(new,indent=2));print('changes',len(new['chord_lobe_recovery']['proposals']))
for p in new['chord_lobe_recovery']['proposals']:
    print(p['old_head_ids'],[h['center']for h in p['lobes']])
raw=detect(gray,new);bb=consolidate(gray,raw);(OUT/'raw-beams.json').write_text(json.dumps(raw,indent=2));(OUT/'beams.json').write_text(json.dumps(bb,indent=2))
print('new relevant beams')
for beam in bb['beams']:
    if any(a['stem_x']>1850 and 1600<h['head_center'][1]<1800 for a in beam['attacks']for h in a['heads']):print(beam['id'],[(a['stem_x'],a['head_ids'],a['physical_beam_count'])for a in beam['attacks']])
