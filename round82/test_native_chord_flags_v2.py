"""Actual shared stems override a missing chord decision before rhythm decode."""
import argparse
import importlib
import json
import sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round82'))
ap=argparse.ArgumentParser();ap.add_argument('--module');ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(exist_ok=False)
case=ROOT/'round73/copisteria-first-v1/jiewo/page-05';mod=importlib.import_module(a.module)if a.module else None
r=mod.plan(case)if mod else{'proposals':[]}
target=[p for p in r['proposals']if 54 in p['member_symbols']and p['root_symbol']==82]
checks=[{'name':'source-simultaneous-cflat4-eflat4-corrects-missing-chord-flag','passed':len(target)==1 and any(c['symbol']==54 and c['new_chord']is True for c in target[0]['changes'])}]
if mod and target:
    p=target[0];gray=cv2.imread(str(case/'source.png'),0);u=p['unit'];s=p['source_cluster']['actual_common_stem'];x=s['x'];y=(s['free_y']+min(b['head']['center'][1]for b in p['bodies']))/2
    erased=gray.copy();erased[round(y-.3*u):round(y+.3*u),round(x-.4*u):round(x+.4*u)]=255
    after=mod.plan(case,gray=erased)
    checks.append({'name':'broken-source-stem-does-not-force-model-chord','passed':not any(54 in p['member_symbols']for p in after['proposals'])})
    raw=json.loads((case/'source.reading.json').read_text())['tokens'];raw['54']['voice']['v']=2
    after=mod.plan(case,token_override=raw)
    checks.append({'name':'different-read-voices-are-not-silently-merged','passed':not any(54 in p['member_symbols']for p in after['proposals'])})
    raw=json.loads((case/'source.reading.json').read_text())['tokens'];raw['54']['onset']=1.5
    after=mod.plan(case,token_override=raw)
    checks.append({'name':'different-source-read-onsets-are-not-forced-simultaneous','passed':not any(54 in p['member_symbols']for p in after['proposals'])})
    raw=json.loads((case/'source.reading.json').read_text())['tokens'];raw['54']['dots']['v']=1
    after=mod.plan(case,token_override=raw)
    checks.append({'name':'different-written-values-are-not-forced-into-one-chord','passed':not any(54 in p['member_symbols']for p in after['proposals'])})
    raw=json.loads((case/'source.reading.json').read_text())['tokens'];raw['54']['chord']=1.0
    after=mod.plan(case,token_override=raw)
    checks.append({'name':'already-valid-chord-decisions-are-left-alone','passed':not any(54 in p['member_symbols']and p['root_symbol']==82 for p in after['proposals'])})
out={'checks':checks,'all_passed':all(c['passed']for c in checks),'proposals':r['proposals']};(a.out/'results.json').write_text(json.dumps(out,indent=2));print(json.dumps({k:v for k,v in out.items()if k!='proposals'},indent=2));assert out['all_passed']
