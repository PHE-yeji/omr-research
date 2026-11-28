"""Actual ink ablations; cached heads and beams cannot substitute erased ink."""
import copy,hashlib,json,sys,time
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round21'))
from measured_backbone import plan,apply
C=ROOT/'round20/first-inference/baseline/page-04';CACHE=ROOT/'round20/first-inference/page-04';OUT=ROOT/'round21/source-controls';OUT.mkdir(exist_ok=True)
seg=json.loads((CACHE/'augmented-segmentation.json').read_text());beams=json.loads((CACHE/'beam-graph.json').read_text());spans=json.loads((CACHE/'source-events.json').read_text())['octave_spans'];u=beams['unit'];im=cv2.imread(str(C/'source.png'),0)
baseline=json.loads((ROOT/'round21/development-v1/plan.json').read_text());pr=baseline['proposals'][0];mi=pr['measure'];tests=[]
def run(name,changed,expect):
    path=OUT/(name+'.png');cv2.imwrite(str(path),changed)
    p=plan(path,C/'source.musicxml',C/'tokens.json',seg,beams,spans,ROOT/'accidental-cnn/experiment3/model.pt')
    actual=any(v['measure']==mi for v in p['proposals']);row={'name':name,'expected_proposal':expect,'actual_proposal':actual,'pass':actual==expect,'source_sha256':hashlib.sha256(path.read_bytes()).hexdigest()};tests.append(row);print(json.dumps(row),flush=True)
run('untouched',im,True)
for g in pr['groups']:
    changed=im.copy();rail=g['proof']['actual_rails'][len(g['proof']['actual_rails'])//2];x1,x2=g['proof']['source_stem_span']
    cv2.line(changed,(round(x1),round(rail['slope']*x1+rail['intercept'])),(round(x2),round(rail['slope']*x2+rail['intercept'])),255,round(rail['thickness']+3))
    run('erase-middle-rail-'+str(g['beam_id']),changed,False)
    changed=im.copy();r=g['rows'][len(g['rows'])//2];h=seg['heads'][r['head_id']];x,y=h['center'];cv2.rectangle(changed,(round(x-.6*u),round(y-.5*u)),(round(x+.6*u),round(y+.5*u)),255,-1)
    run('erase-head-'+str(r['head_id']),changed,False)
for r in pr['ordinary']:
    if r['proof']['type']!='quarter'and not r['proof']['dots']:continue
    changed=im.copy();s=r['proof']['stem'];x=s['x'];y1,y2=sorted([s['head_y'],s['free_y']]);a=round(y1+.4*(y2-y1));b=round(y1+.65*(y2-y1));cv2.rectangle(changed,(round(x-.25*u),a),(round(x+.25*u),b),255,-1)
    run('erase-backbone-stem-'+str(r['head_id']),changed,False)
    for dot in r['proof']['dots']:
        changed=im.copy();x,y,w,h=dot;changed[y-2:y+h+2,x-2:x+w+2]=255;run('erase-dot-'+str(r['head_id']),changed,False)
# A far-away unchanged margin patch is a negative control.
changed=im.copy();changed[:20,:20]=255;run('erase-paper-margin',changed,True)
(OUT/'results.json').write_text(json.dumps({'tests':tests,'passed':sum(v['pass']for v in tests),'total':len(tests),'all_passed':all(v['pass']for v in tests)},indent=2))
assert all(v['pass']for v in tests)
