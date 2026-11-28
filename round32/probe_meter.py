import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
import cv2
from PIL import Image
from source_meter_glyphs import detect
CASE=ROOT/'round32/full-before-meter-fix/baseline/page-01';seg=json.loads((CASE/'segmentation.json').read_text());gray=cv2.imread(str(CASE/'source.png'),0);p=detect(gray,seg);(ROOT/'round32/old-first-meter.json').write_text(json.dumps(p,indent=2));Image.fromarray(gray).crop((350,410,680,850)).save(ROOT/'round32/first-signature.png');tokens=json.loads((CASE/'tokens.json').read_text());print(json.dumps({'accepted':[{'staff':r['staff_index'],'n':r['numerator'],'d':r['denominator']}for r in p['accepted']],'review_count':len(p['review']),'time_tokens':[t for voice in tokens for t in voice if t['rhythm'].startswith('timeSignature')],'first_staff_lines':seg['staffs'][0]['points'][0]['source_lines']},indent=2))
