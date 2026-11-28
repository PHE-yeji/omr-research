"""An actually printed sharp must be proved, never imputed from the key."""
import argparse
import importlib
import json
import sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round80')]
ap=argparse.ArgumentParser();ap.add_argument('--module');ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(exist_ok=False)
case=ROOT/'round73/copisteria-first-v1/yingshanhong/page-04';base=ROOT/'round79/final-candidates-v2/yingshanhong/page-04/candidate.musicxml'
mod=importlib.import_module(a.module)if a.module else None
result=mod.plan(case,base)if mod else{'proposals':[]}
found=[p for p in result['proposals']if p['part']==2 and p['measure']==15 and p['onset']=='3/4'and p['duration']=='1/4'and p['pitch']=={'step':'E','alter':1,'octave':3}]
checks=[{'name':'source-e-sharp3-sixteenth-with-printable-sharp','passed':len(found)==1 and found[0].get('explicit_accidental',{}).get('kind')=='sharp'}]
if mod and found:
    gray=cv2.imread(str(case/'source.png'),0);x,y,w,h=found[0]['explicit_accidental']['glyph']['box'];gray[y:y+h,x:x+w]=255
    after=mod.plan(case,base,gray=gray)
    checks.append({'name':'erased-explicit-sharp-is-not-restored-from-key-or-token','passed':not any(p['part']==2 and p['measure']==15 for p in after['proposals'])})
r={'checks':checks,'all_passed':all(c['passed']for c in checks),'proposals':result['proposals']};(a.out/'results.json').write_text(json.dumps(r,indent=2));print(json.dumps({k:v for k,v in r.items()if k!='proposals'},indent=2));assert r['all_passed']
