"""Real-source control: notation stems must not merge separate lyric baselines."""
import argparse
import json
from pathlib import Path
import cv2

ROOT = Path(__file__).resolve().parents[1]
ap = argparse.ArgumentParser()
ap.add_argument('--legacy',action='store_true')
ap.add_argument('--out',type=Path,required=True)
a = ap.parse_args()
a.out.mkdir(exist_ok=False)
if a.legacy:
    from source_lyric_rows import find_rows
else:
    from source_lyric_rows_v2 import find_rows
p = ROOT/'round72'
gray = cv2.imread(str(p/'pages/chishui/page-02/source.png'),0)
seg = json.loads((p/'homr-first-v1/chishui/page-02/segmentation.json').read_text())
ocr = json.loads((p/'ocr-v4-first/chishui/page-02/ocr.json').read_text(encoding='utf-8'))
rows = find_rows(gray,seg,ocr)
tests = [{'name':f'actual_chinese_lyric_baseline_on_physical_staff_{si}',
          'passed':any(r['staff_index']==si for r in rows)}for si in [0,1,4,5,8]]
record = {'tests':tests,'all_passed':all(r['passed']for r in tests),'rows':rows,'source_not_modified':True}
(a.out/'results.json').write_text(json.dumps(record,indent=2))
print(json.dumps(tests,indent=2),flush=True)
assert record['all_passed']
