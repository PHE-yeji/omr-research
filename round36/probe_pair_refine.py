import json,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'rhythm'));from sloped_stacks import refine
gray=cv2.imread(str(ROOT/'round34/unseen-new-work/first-inference/baseline/page-01/source.png'),0);notes={r['token']:r for r in json.loads((ROOT/'round36/source-values.json').read_text())};u=json.loads((ROOT/'round36/source-clock-inventory.json').read_text())['unit'];rows=json.loads((ROOT/'round36/pair-rail-probe.json').read_text());out=[]
for row in rows:
    for p in row['pairs']:
        if not p['actual_line']:continue
        attacks=[{'stem_x':notes[t]['source_value']['stem']['x'],'head_ids':[notes[t]['head_id']],'heads':[{'head_id':notes[t]['head_id'],'head_center':notes[t]['head']['center'],'stem_x':notes[t]['source_value']['stem']['x'],'stem_direction':notes[t]['source_value']['stem']['direction']}]}for t in p['tokens']];beam={**p['actual_line'],'attacks':attacks};r=refine(gray,beam,u);out.append({'tokens':p['tokens'],'dx_spaces':(attacks[-1]['stem_x']-attacks[0]['stem_x'])/u,'refine':r})
(ROOT/'round36/pair-refine-probe.json').write_text(json.dumps(out,indent=2));print(json.dumps([{'tokens':r['tokens'],'dx_spaces':r['dx_spaces'],'count':None if r['refine']is None else r['refine']['count']}for r in out],indent=2))
