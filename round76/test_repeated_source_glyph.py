"""A missing source glyph needs a matching same-page, source-labeled exemplar."""
import argparse
import copy
import importlib
import json
from pathlib import Path
import cv2

ROOT=Path(__file__).resolve().parents[1]
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--module');ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    a.out.mkdir(exist_ok=False)
    rows=load(ROOT/'round76/corroborated-rows-v1/chishui/page-02/rows.json')['rows']
    other=load(ROOT/'round72/lyric-rows-v5-server/chishui/page-02/rows.json')['rows']
    gray=cv2.imread(str(ROOT/'round72/pages/chishui/page-02/source.png'),0)
    result={'proposals':[]}
    if a.module:
        m=importlib.import_module(a.module);result=m.plan(gray,rows,other)
    chosen=[p for p in result['proposals']if p['row_id']==1 and p['text']=='唻']
    checks=[{'name':'unread-original-glyph-has-a-same-page-lai-exemplar','passed':len(chosen)==1}]
    if a.module:
        erased=gray.copy();erased[600:655,1615:1675]=255
        rejected=m.plan(erased,rows,other)
        checks.append({'name':'erased-source-glyph-produces-no-lai','passed':not any(p['row_id']==1 and p['text']=='唻'for p in rejected['proposals'])})
        partial=gray.copy();partial[600:655,1635:1675]=255
        rejected=m.plan(partial,rows,other)
        checks.append({'name':'remaining-mouth-fragment-does-not-match-complete-lai','passed':not any(p['row_id']==1 and p['text']=='唻'for p in rejected['proposals'])})
        rejected=m.plan(gray,rows,[])
        checks.append({'name':'unlabeled-page-does-not-invent-template-text','passed':not rejected['proposals']})
        disagree=copy.deepcopy(other)
        for row in disagree:
            for segment in row['segments']:
                for char in segment['characters']:
                    if char['text']=='唻':char['text']='哎'
        rejected=m.plan(gray,rows,disagree)
        checks.append({'name':'second-decoder-text-disagreement-removes-lai-exemplar','passed':not any(p['text']=='唻'for p in rejected['proposals'])})
        checks.append({'name':'short-punctuation-is-not-promoted-to-a-sung-character','passed':not any(p['row_id']==1 and p['glyph']['box']==[588,640,595,649]for p in result['proposals'])})
    output={'checks':checks,'all_passed':all(c['passed']for c in checks),'proposals':result['proposals']}
    (a.out/'results.json').write_text(json.dumps(output,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in output.items()if k!='proposals'},ensure_ascii=False,indent=2));assert output['all_passed']
