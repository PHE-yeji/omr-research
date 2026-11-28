"""Engraved left bracket and source grace groups can locate a parenthesized lyric."""
import argparse
import importlib
import json
from pathlib import Path
import cv2

ROOT=Path(__file__).resolve().parents[1]
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--module');ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    a.out.mkdir(exist_ok=False)
    case=ROOT/'round73/copisteria-first-v1/yingshanhong/page-02'
    candidate=ROOT/'round74/source-pitch-candidates-v1/yingshanhong/page-02/candidate.musicxml'
    rows=load(ROOT/'round77/cross-view-rows-v1/yingshanhong/page-02/rows.json')['rows']
    gray=cv2.imread(str(case/'source.png'),0);result={'proposals':[]}
    if a.module:
        m=importlib.import_module(a.module);result=m.plan(case,candidate,rows,gray)
    checks=[{'name':'source-left-parenthesis-locates-owning-half-note','passed':any(r['row_id']==0 and r['text']=='呦'and r['note_ordinal_with_rests']==6 for r in result['proposals'])},
        {'name':'source-grace-group-lyric-locates-principal-note','passed':any(r['row_id']==1 and r['text']=='呦'and r['note_ordinal_with_rests']==19 for r in result['proposals'])}]
    if a.module:
        erased=gray.copy();erased[350:395,868:883]=255
        rejected=m.plan(case,candidate,rows,erased)
        checks.append({'name':'missing-actual-parenthesis-cannot-prove-offset','passed':not any(r['row_id']==0 and r['text']=='呦'for r in rejected['proposals'])})
        erased=gray.copy();erased[970:1004,838:866]=255
        rejected=m.plan(case,candidate,rows,erased)
        checks.append({'name':'missing-principal-head-precludes-grace-lyric-attachment','passed':not any(r['row_id']==1 and r['text']=='呦'for r in rejected['proposals'])})
        erased=gray.copy();erased[941:960,810:830]=255
        rejected=m.plan(case,candidate,rows,erased)
        checks.append({'name':'broken-short-grace-rail-cannot-authorize-attachment','passed':not any(r['row_id']==1 and r['text']=='呦'for r in rejected['proposals'])})
    output={'checks':checks,'all_passed':all(c['passed']for c in checks),'proposals':result['proposals']}
    (a.out/'results.json').write_text(json.dumps(output,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in output.items()if k!='proposals'},indent=2));assert output['all_passed']
