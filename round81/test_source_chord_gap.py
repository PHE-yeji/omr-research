"""A source fused chord fills one rhythmic slot, not two sequential slots."""
import argparse
import copy
import importlib
import json
import sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round81'))
ap=argparse.ArgumentParser();ap.add_argument('--module');ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(exist_ok=False)
case=ROOT/'round73/copisteria-first-v1/chishui/page-04';file=ROOT/'round80/final-candidates-v1/chishui/page-04/candidate.musicxml'
mod=importlib.import_module(a.module)if a.module else None
result=mod.plan(case,file)if mod else{'proposals':[]}
target=[p for p in result['proposals']if p['part']==3 and p['measure']==1 and p['onset']=='3/4'and p['duration']=='1/4']
checks=[{'name':'actual-a4-c5-sixteenth-chord-fills-single-quarter-beat-gap','passed':len(target)==1 and [b['pitch']for b in target[0]['bodies']]==[{'step':'A','alter':0,'octave':4},{'step':'C','alter':0,'octave':5}]}]
if mod and target:
    p=target[0];u=p['unit'];gray=cv2.imread(str(case/'source.png'),0)
    for i,b in enumerate(p['bodies']):
        x,y=b['head']['center'];erased=gray.copy();erased[round(y-.38*u):round(y+.38*u),round(x-.65*u):round(x+.65*u)]=255
        after=mod.plan(case,file,gray=erased)
        checks.append({'name':f'erased-source-body-{i}-cannot-invent-chord','passed':not any(q['part']==3 and q['measure']==1 for q in after['proposals'])})
    stem=p['source_cluster']['actual_common_stem'];sx=stem['x'];fy=stem['free_y'];hy=min(b['head']['center'][1]for b in p['bodies']);sy=(fy+hy)/2;erased=gray.copy();erased[round(sy-.3*u):round(sy+.3*u),round(sx-.3*u):round(sx+.3*u)]=255
    after=mod.plan(case,file,gray=erased)
    checks.append({'name':'broken-common-source-stem-refuses-chord','passed':not any(q['part']==3 and q['measure']==1 for q in after['proposals'])})
    link=p['source_primary_beam_voice_links'][0];sx1=link['source_neighbor_value']['stem']['x'];sx2=p['bodies'][0]['source_value']['stem']['x'];mx=(sx1+sx2)/2;rail=link['source_rail'];my=rail['slope']*mx+rail['intercept']
    erased=gray.copy();erased[round(my-1.1*u):round(my+1.1*u),round(mx-.8*u):round(mx+.8*u)]=255
    after=mod.plan(case,file,gray=erased)
    checks.append({'name':'broken-source-voice-beam-refuses-chord-ownership','passed':not any(q['part']==3 and q['measure']==1 for q in after['proposals'])})
    seg=json.loads((ROOT/'round72/homr-first-v1/chishui/page-04/segmentation.json').read_text());seg['heads'].append(copy.deepcopy(p['independent_fused_head']))
    after=mod.plan(case,file,segmentation=seg)
    checks.append({'name':'duplicate-source-blob-refuses-ambiguous-ownership','passed':not any(q['part']==3 and q['measure']==1 for q in after['proposals'])})
r={'checks':checks,'all_passed':all(c['passed']for c in checks),'proposals':result['proposals']};(a.out/'results.json').write_text(json.dumps(r,indent=2));print(json.dumps({k:v for k,v in r.items()if k!='proposals'},indent=2));assert r['all_passed']
