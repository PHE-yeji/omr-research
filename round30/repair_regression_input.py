"""Recover the missing derived geometry from the preserved same-image source."""
import json,sys,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round30'),str(ROOT/'scripts'),str(ROOT/'rhythm')]
import cv2
from numbered_clock import plan,apply
load=lambda p:json.loads(p.read_text())
for r in load(ROOT/'round18/prior-regression-final/results.json'):
    if r['case']not in ['liebestraum-p5','rhapsody-p5']:continue
    case=Path(r['source_baseline']);old=Path(r['input_beams']).parent;geometry=ROOT/'round14/full-regression'/r['case'];out=ROOT/'round30/regression-recovered'/r['case'];out.mkdir(parents=True,exist_ok=True)
    provenance=load(geometry/'source-events.json');assert hashlib.sha256(Path(provenance['source']).read_bytes()).digest()==hashlib.sha256((case/'source.png').read_bytes()).digest()
    seg=load(geometry/'augmented-segmentation.json');p=plan(case/'source.png',case/'source.musicxml',case/'tokens.json',seg,load(Path(r['input_beams'])),load(old/'source-events.json')['octave_spans']);before=ROOT/'round29/current-replay'/r['case']/'candidate.musicxml';a=apply(p,before,out/'candidate.musicxml');(out/'plan.json').write_text(json.dumps(p,indent=2));row={'case':r['case'],'proposals':len(p['proposals']),'changes':a['changes'],'withheld':a['withheld'],'byte_identical':before.read_bytes()==(out/'candidate.musicxml').read_bytes(),'missing_derived_geometry_recovered_from_same_image':True,'geometry_source':str(geometry/'augmented-segmentation.json'),'source_image_sha256_verified':True,'prototype_sha256':hashlib.sha256((ROOT/'round30/numbered_clock.py').read_bytes()).hexdigest()};(out/'result.json').write_text(json.dumps(row,indent=2));print(json.dumps(row),flush=True)
