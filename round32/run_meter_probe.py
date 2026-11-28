import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round32'));from multi_meter_glyphs import detect
import cv2
CASE=ROOT/'round32/full-before-meter-fix/baseline/page-01';p=detect(cv2.imread(str(CASE/'source.png'),0),json.loads((CASE/'segmentation.json').read_text()));(ROOT/'round32/new-first-meter.json').write_text(json.dumps(p,indent=2));print(json.dumps({'accepted':[{'staff':r['staff_index'],'n':r['numerator'],'d':r['denominator'],'upper':r['upper']['classification'],'lower':r['lower']['classification']}for r in p['accepted']],'review':p['review']},indent=2))
