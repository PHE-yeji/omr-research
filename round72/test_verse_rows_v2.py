"""Source regression: two printed Chinese lyric rows must not interleave."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ap = argparse.ArgumentParser()
ap.add_argument('--legacy',action='store_true')
ap.add_argument('--out',type=Path,required=True)
a = ap.parse_args()
a.out.mkdir(exist_ok=False)
page = ROOT/'round72'
if a.legacy:
    d = json.loads((page/'ocr-v4-first/taohua/page-01/ocr.json').read_text(encoding='utf-8'))
    boxes = [l for l in d['lines'] if 1295 < min(q[1] for q in l['box']) < 1400]
    rows = [{'text':''.join(l['text'] for l in boxes),'top':1295,'bottom':1411}]
else:
    import cv2
    from source_lyric_rows_v2 import find_rows, read_rows
    from rapidocr import RapidOCR
    image = cv2.imread(str(page/'pages/taohua/page-01/source.png'),0)
    segmentation = json.loads((page/'homr-first-v1/taohua/page-01/segmentation.json').read_text())
    ocr = json.loads((page/'ocr-v4-first/taohua/page-01/ocr.json').read_text(encoding='utf-8'))
    spans = [r for r in find_rows(image,segmentation,ocr) if r['staff_index']==2]
    engine = RapidOCR(params={'EngineConfig.onnxruntime.intra_op_num_threads':2,
                             'EngineConfig.onnxruntime.inter_op_num_threads':2,
                             'Det.limit_type':'max','Det.limit_side_len':2304,
                             'Global.max_side_len':4096,'Global.text_score':0.0,
                             'Global.return_word_box':True,'Global.return_single_char_box':True,
                             'Global.log_level':'warning','Global.font_path':'C:/Windows/Fonts/msyh.ttc'})
    rows = read_rows(image,spans,engine,a.out)
tests = [{'name':'two_distinct_lyric_baselines', 'passed':len(rows)==2},
         {'name':'first_verse_source_prefix','passed':bool(rows and '正月阳雀飞上' in rows[0]['text'].replace(' ',''))},
         {'name':'second_verse_source_prefix','passed':bool(len(rows)>1 and '四月花开百样红' in rows[1]['text'].replace(' ',''))}]
(a.out/'results.json').write_text(json.dumps({'tests':tests,'rows':rows,'all_passed':all(r['passed']for r in tests)},ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'tests':tests,'texts':[r['text']for r in rows]},ensure_ascii=False,indent=2),flush=True)
assert all(r['passed'] for r in tests)
