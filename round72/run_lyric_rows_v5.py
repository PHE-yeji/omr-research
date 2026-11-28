"""Reread separated source baselines on every supplied page."""
import hashlib
import json
import time
from pathlib import Path
import cv2
from rapidocr import RapidOCR
from rapidocr.utils.typings import OCRVersion,ModelType
from source_lyric_rows_v2 import find_rows,read_rows

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'round72/lyric-rows-v5-server'
OUT.mkdir(exist_ok=False)
sha = lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
load = lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
frozen = [{'path':str(p),'sha256':sha(p)}for p in [Path(__file__).resolve(),ROOT/'round72/source_lyric_rows_v2.py']]
(OUT/'frozen-inputs.json').write_text(json.dumps(frozen,indent=2))
engine = RapidOCR(params={'EngineConfig.onnxruntime.intra_op_num_threads':2,
                         'EngineConfig.onnxruntime.inter_op_num_threads':2,
                         'Det.limit_type':'max','Det.limit_side_len':2304,
                         'Global.max_side_len':4096,'Global.text_score':0.0,
                         'Global.return_word_box':True,'Global.return_single_char_box':True,
                         'Rec.ocr_version':OCRVersion.PPOCRV5,'Rec.model_type':ModelType.SERVER,
                         'Global.log_level':'warning','Global.font_path':'C:/Windows/Fonts/msyh.ttc'})
records = []
for p in load(ROOT/'round72/page-inputs.json'):
    work,page = p['work'],p['page']
    out = OUT/work/f'page-{page:02}'
    out.mkdir(parents=True)
    before = sha(p['image'])
    started = time.perf_counter()
    gray = cv2.imread(p['image'],0)
    seg = load(ROOT/f'round72/homr-first-v1/{work}/page-{page:02}/segmentation.json')
    ocr = load(ROOT/f'round72/ocr-v4-first/{work}/page-{page:02}/ocr.json')
    rows = find_rows(gray,seg,ocr)
    (out/'source-row-proposals.json').write_text(json.dumps(rows,indent=2))
    results = read_rows(gray,rows,engine,out/'rows')
    (out/'rows.json').write_text(json.dumps({'source':p,'rows':results,'lyric_completeness_verified':False},ensure_ascii=False,indent=2),encoding='utf-8')
    (out/'text.txt').write_text('\n'.join(f"staff{r['staff_index']}: {r['text']}"for r in results),encoding='utf-8')
    assert before==sha(p['image'])==p['sha256']
    record = {'work':work,'page':page,'proposed_rows':len(rows),'rows_with_cjk':sum(any('\u4e00'<=c<='\u9fff'for c in r['text'])for r in results),
              'cjk_characters':sum('\u4e00'<=c<='\u9fff'for r in results for c in r['text']),
              'seconds':round(time.perf_counter()-started,2),'source_unchanged':True,'perfect_lyric_support_verified':False}
    records.append(record)
    (OUT/'progress.json').write_text(json.dumps(records,indent=2))
    print(json.dumps(record),flush=True)
assert all(sha(r['path'])==r['sha256']for r in frozen)
(OUT/'results.json').write_text(json.dumps({'pages':records,'all28_pages_scanned':len(records)==28,
                                          'all_frozen_inputs_unchanged':True,'general_goal_complete':False},indent=2))
