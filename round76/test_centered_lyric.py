"""A parenthesized lyric centered on an actual beam belongs to its first attack."""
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
    case=ROOT/'round73/copisteria-first-v1/yingshanhong/page-01'
    candidate=ROOT/'round74/source-pitch-candidates-v1/yingshanhong/page-01/candidate.musicxml'
    rows=load(ROOT/'round76/source-enriched-rows-v1/yingshanhong/page-01/rows.json')['rows']
    gray=cv2.imread(str(case/'source.png'),0)
    proposals=[]
    if a.module:
        m=importlib.import_module(a.module);proposals=m.plan(case,candidate,rows,gray)['proposals']
    matches=[p for p in proposals if p['text']=='呦'and p['note_ordinal_with_rests']==4]
    checks=[{'name':'centered-parenthesized-yo-attaches-to-source-beam-first-note','passed':len(matches)==1}]
    if a.module:
        erased=gray.copy();erased[1815:1855,940:966]=255
        rejected=m.plan(case,candidate,rows,erased)['proposals']
        checks.append({'name':'broken-original-beam-cannot-authorize-centered-attachment','passed':not any(p['text']=='呦'for p in rejected)})
        erased=gray.copy();erased[1880:1940,925:980]=255
        rejected=m.plan(case,candidate,rows,erased)['proposals']
        checks.append({'name':'missing-source-glyph-cannot-authorize-centered-attachment','passed':not any(p['text']=='呦'for p in rejected)})
        changed=copy.deepcopy(rows)
        for r in changed:
            for s in r['segments']:
                s['characters']=[c for c in s['characters']if c['text']not in ['(',')','（','）']]
        rejected=m.plan(case,candidate,changed,gray)['proposals']
        checks.append({'name':'unparenthesized-text-keeps-normal-syllable-alignment','passed':not any(p['text']=='呦'for p in rejected)})
    result={'checks':checks,'all_passed':all(c['passed']for c in checks),'proposals':proposals}
    (a.out/'results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items()if k!='proposals'},indent=2));assert result['all_passed']
