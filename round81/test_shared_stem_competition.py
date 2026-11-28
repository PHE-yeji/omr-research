"""Only complete shared-stem explanations should compete for a source chord."""
import argparse
import importlib
import json
import sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round81'),str(ROOT/'round68'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
ap=argparse.ArgumentParser();ap.add_argument('--module',required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(exist_ok=False)
l=json.loads((ROOT/'round73/copisteria-first-v1/jiewo/page-05/layout.json').read_text());seg=json.loads((ROOT/'round72/homr-first-v1/jiewo/page-05/segmentation.json').read_text());u=(l['staves'][7]['y1']-l['staves'][7]['y0'])/4
q=[l['syms'][i]['box']for i in [82,54]];box=[min(b[0]for b in q),min(b[1]for b in q),max(b[2]for b in q),max(b[3]for b in q)];head={'center':[(box[0]+box[2])/2,(box[1]+box[3])/2],'size':[box[2]-box[0],box[3]-box[1]]}
gray=cv2.imread(str(ROOT/'round72/pages/jiewo/page-05/source.png'),0);reader=importlib.import_module(a.module).read;proof=reader(gray,head,seg['staffs'][7],u)
checks=[{'name':'source-simultaneous-quarter-heads-share-one-complete-stem','passed':proof['accepted']}]
if proof['accepted']:
    stem=proof['actual_common_stem'];sx=stem['x'];fy=stem['free_y'];hy=min(b['head']['center'][1]for b in proof['bodies']);sy=(fy+hy)/2
    erased=gray.copy();erased[round(sy-.3*u):round(sy+.3*u),round(sx-.4*u):round(sx+.4*u)]=255
    checks.append({'name':'erased-common-stem-does-not-become-a-chord','passed':not reader(erased,head,seg['staffs'][7],u)['accepted']})
    faded=gray.copy();faded[round(fy):round(hy-.8*u),round(sx-.4*u):round(sx+.4*u)]=138
    checks.append({'name':'continuous-gray-only-stripe-is-not-a-dark-source-stem','passed':not reader(faded,head,seg['staffs'][7],u)['accepted']})
    old=json.loads((ROOT/'round79/crop-detector-v1/15.json').read_text());oldseg=json.loads((ROOT/'round72/homr-first-v1/chishui/page-04/segmentation.json').read_text());oldgray=cv2.imread(old['source'],0)
    checks.append({'name':'existing-dark-source-sixteenth-cluster-remains-positive','passed':reader(oldgray,old['source_head'],oldseg['staffs'][old['approximate_physical_staff']],old['source_unit'])['accepted']})
r={'checks':checks,'all_passed':all(c['passed']for c in checks),'proof':proof};(a.out/'results.json').write_text(json.dumps(r,indent=2));print(json.dumps({k:v for k,v in r.items()if k!='proof'},indent=2),proof.get('reason'));assert r['all_passed']
