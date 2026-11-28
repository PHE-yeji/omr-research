"""Independent source transcription of clear lyric rows, including lost glyphs."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ap = argparse.ArgumentParser()
ap.add_argument('--rows', type=Path, required=True)
ap.add_argument('--out', type=Path, required=True)
a = ap.parse_args()
a.out.mkdir(exist_ok=False)
def cjk(t):
    return ''.join(c for c in t if '\u4e00' <= c <= '\u9fff')
def first(work, page, staff, verse=0):
    rows=json.loads((a.rows/work/f'page-{page:02}'/'rows.json').read_text(encoding='utf-8'))['rows']
    return [r for r in rows if r['staff_index']==staff][verse]
j = first('jiewo',10,0)
t = first('taohua',1,2,1)
checks = [
    {'name':'source-borrow-me-not-omitted','passed':'借我' in j['text'],'observed':j['text']},
    {'name':'complete-printed-choral-row','expected':'你说这已是冬天借我一场秋',
     'observed':cjk(j['text']),'passed':cjk(j['text'])=='你说这已是冬天借我一场秋'},
    {'name':'second-verse-remains-separate','expected':'四月花开百样红哎春风一缕',
     'observed':cjk(t['text']),'passed':cjk(t['text'])=='四月花开百样红哎春风一缕'},
]
(a.out/'results.json').write_text(json.dumps({'checks':checks,'passed':all(c['passed']for c in checks),
    'reference_basis':'direct visual transcription of original page, before crop repair',
    'whole_score_lyrics_verified':False},ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(checks,ensure_ascii=False,indent=2))
assert all(c['passed']for c in checks)
