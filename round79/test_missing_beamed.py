"""Development regressions from source-confirmed missing beamed notes."""
import argparse
import copy
import importlib
import json
import sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'round79'))

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--module');ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    a.out.mkdir(exist_ok=False);checks=[]
    mod=importlib.import_module(a.module)if a.module else None
    expected=[('chishui',1,2,13,'1','F',4,'1/2'),('chishui',2,2,5,'7/4','C',5,'1/4'),
        ('chishui',6,1,2,'3/4','A',4,'1/4'),('chishui',6,1,8,'3/4','C',5,'1/4'),
        ('chishui',7,1,7,'3/4','C',5,'1/4'),('yingshanhong',2,2,4,'3/4','D',4,'1/4'),
        ('jiewo',8,5,4,'5/4','C',5,'1/4')]
    plans={}
    for work,page,part,bar,onset,step,octave,duration in expected:
        key=(work,page)
        if key not in plans:
            folder=f'{work}/page-{page:02}'
            plans[key]=mod.plan(ROOT/'round73/copisteria-first-v1'/folder,ROOT/'round78/final-candidates-v4'/folder/'candidate.musicxml')if mod else {'proposals':[]}
        matches=[p for p in plans[key]['proposals']if (p['part'],p['measure'],p['onset'],p['pitch']['step'],p['pitch']['octave'],p['duration'])==(part,bar,onset,step,octave,duration)]
        checks.append({'name':f'{work}-p{page}-part{part}-m{bar}-onset{onset}-source-note','passed':len(matches)==1})
    if mod:
        case=ROOT/'round73/copisteria-first-v1/chishui/page-06';base=ROOT/'round78/final-candidates-v4/chishui/page-06/candidate.musicxml'
        original=plans[('chishui',6)]['proposals'];target=next(p for p in original if p['measure']==8)
        h=target['independent_head'];x,y=h['center'];u=target['unit'];gray=cv2.imread(str(case/'source.png'),0)
        erased=gray.copy();erased[round(y-.5*u):round(y+.5*u),round(x-.7*u):round(x+.7*u)]=255
        p=mod.plan(case,base,gray=erased)
        checks.append({'name':'source-head-erasure-rejects-recovery','passed':not any(p['measure']==8 for p in p['proposals'])})
        s=target['source_value']['stem'];erased=gray.copy();sx=s['x'];sy=(s['head_y']+s['free_y'])/2
        erased[round(sy-.3*u):round(sy+.3*u),round(sx-.3*u):round(sx+.3*u)]=255
        p=mod.plan(case,base,gray=erased)
        checks.append({'name':'broken-source-stem-rejects-recovery','passed':not any(p['measure']==8 for p in p['proposals'])})
        seg=json.loads((ROOT/'round72/homr-first-v1/chishui/page-06/segmentation.json').read_text());seg['heads'].append(copy.deepcopy(h))
        p=mod.plan(case,base,segmentation=seg)
        checks.append({'name':'duplicate-independent-head-rejects-ambiguity','passed':not any(p['measure']==8 for p in p['proposals'])})
    result={'checks':checks,'all_passed':all(c['passed']for c in checks),'plans':list(plans.values()),'development_controls_not_whole_score_accuracy':True}
    (a.out/'results.json').write_text(json.dumps(result,indent=2))
    print(json.dumps({k:v for k,v in result.items()if k!='plans'},indent=2));assert result['all_passed']
if __name__=='__main__':main()
