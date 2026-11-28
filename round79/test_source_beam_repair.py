"""New notes receive only beam groups supported by continuous source ink."""
import argparse
import importlib
import json
import sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round79'))
ap=argparse.ArgumentParser();ap.add_argument('--module');ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(exist_ok=False)
expected={('chishui',1,13):{'1':'begin'},('chishui',2,5):{'1':'end','2':'end'},
    ('chishui',6,2):{'1':'end','2':'backward hook'},('chishui',6,8):{'1':'end','2':'end'},
    ('chishui',7,7):{'1':'end','2':'end'},('yingshanhong',2,4):{'1':'end','2':'end'},
    ('jiewo',8,4):{'1':'continue','2':'continue'}}
checks=[]
mod=importlib.import_module(a.module)if a.module else None
for (work,page,bar),want in expected.items():
    folder=f'{work}/page-{page:02}';file=ROOT/'round79/music-recovery-v1'/folder/'audit.json';audit=json.loads(file.read_text())
    proposals=mod.plan(ROOT/'round73/copisteria-first-v1'/folder,audit)if mod else []
    matches=[p for p in proposals if p['measure']==bar and p['new_beams']==want]
    checks.append({'name':f'{work}-p{page}-m{bar}-continuous-source-beam-group','passed':len(matches)==1})
if mod:
    case=ROOT/'round73/copisteria-first-v1/chishui/page-06';audit=json.loads((ROOT/'round79/music-recovery-v1/chishui/page-06/audit.json').read_text())
    original=mod.plan(case,audit);target=next(p for p in original if p['measure']==8)
    before=next(n for n in target['source_neighbors']if n['side']=='before');s=target['source_value']['stem'];t=before['source_value']['stem']
    u=audit['insertions'][-1]['proposal']['unit'];x=(s['x']+t['x'])/2;y=(s['free_y']+t['free_y'])/2
    gray=cv2.imread(str(case/'source.png'),0);gray[round(y-1.8*u):round(y+1.8*u),round(x-.8*u):round(x+.8*u)]=255
    changed=mod.plan(case,audit,gray=gray)
    checks.append({'name':'erased-connecting-rails-cannot-extend-beam','passed':not any(p['measure']==8 for p in changed)})
result={'checks':checks,'all_passed':all(c['passed']for c in checks)};(a.out/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));assert result['all_passed']
