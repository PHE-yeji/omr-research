"""Trace review heads through native detection, reading and source ownership."""
import json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
load = lambda p: json.loads(p.read_text(encoding='utf-8'))
rows = load(ROOT/'round79/strong-source-review-v1/inventory.json')
traces = []
for i, r in enumerate(rows, 1):
    folder = f"{r['work']}/page-{r['page']:02}"
    case = ROOT/'round73/copisteria-first-v1'/folder
    layout = load(case/'layout.json')
    reading = load(case/'source.reading.json')['tokens']
    own = load(ROOT/'round73/source-provenance-v1'/folder/'provenance.json')['notes']
    x,y = r['source_head']['center']; u=r['source_unit']
    def distance(box):
        return float(np.hypot((box[0]+box[2])/2-x, (box[1]+box[3])/2-y)/u)
    candidates=[]
    for si,s in enumerate(layout['syms']):
        if distance(s['box']) > 3: continue
        token=reading.get(str(si),{})
        candidates.append({'symbol':si, 'class':s['cls'], 'distance':round(distance(s['box']),3),
            'box':s['box'],'staff':s.get('staff'), 'bar':s.get('bar'),
            'reading':{k:v for k,v in token.items() if not k.endswith('_p')},
            'owners':[n for n in own if n.get('proof') and n['proof'].get('symbol_index')==si]})
    candidates.sort(key=lambda s:s['distance'])
    emitted=sorted([n for n in own if n['pitched'] and n.get('proof') and n['proof'].get('source_box')],
        key=lambda n:distance(n['proof']['source_box']))[:3]
    traces.append({'review_index':i, **r, 'nearby_symbols':candidates,
        'closest_emitted':[{'distance':round(distance(n['proof']['source_box']),3),**n} for n in emitted]})
    print(i,r['work'],r['page'],r['independent_head_id'],
        [(s['symbol'],s['class'],s['distance'],len(s['owners'])) for s in candidates[:3]],
        'closest',[(round(distance(n['proof']['source_box']),2),n['proof']['written_event']['step']+n['proof']['written_event']['octave']) for n in emitted[:1]])
(ROOT/'round79/strong-source-review-v1/traces.json').write_text(json.dumps(traces,indent=2),encoding='utf-8')
