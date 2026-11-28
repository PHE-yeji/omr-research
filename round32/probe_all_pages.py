import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round32'));from multi_meter_glyphs import detect
import cv2
OUT=ROOT/'round32/all-page-meter-probe';OUT.mkdir(exist_ok=True);rows=[]
for page in range(1,6):
    case=ROOT/f'round32/full-before-meter-fix/baseline/page-{page:02}';seg=json.loads((case/'segmentation.json').read_text());p=detect(cv2.imread(str(case/'source.png'),0),seg);tokens=json.loads((case/'tokens.json').read_text());(OUT/f'page-{page:02}.json').write_text(json.dumps(p,indent=2));rows.append({'page':page,'accepted':[[r['staff_index'],r['numerator'],r['denominator']]for r in p['accepted']],'review_count':len(p['review']),'time_tokens':[t for voice in tokens for t in voice if t['rhythm'].startswith('timeSignature')]})
(OUT/'results.json').write_text(json.dumps(rows,indent=2));print(json.dumps(rows,indent=2))
