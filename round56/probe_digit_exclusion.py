import json,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round56'))
from source_beam_digit_exclusion import read
p=json.loads((ROOT/'round56/page1-clock-plan-v4.json').read_text());out=[]
for q in p['proposals']:
    for kind,path in [('actual',p['inference_inputs']['image']),('injected',ROOT/f'round56/source-controls-{0 if q["measure"]==10 else 1}/m{q["measure"]}_printed_tuplet.png')]:
        g=cv2.imread(str(path),0)
        for group in q['source_full_beam_groups']:
            r=read(g,group['source_rail_group'],q['unit']);out.append({'measure':q['measure'],'kind':kind,'proof':r});print(json.dumps({'measure':q['measure'],'kind':kind,'excluded':r['excluded'],'worst':max(r['per_class_worst'],key=lambda x:x['maximum_source_support'])}),flush=True)
(ROOT/'round56/digit-exclusion-probe.json').write_text(json.dumps(out,indent=2))
