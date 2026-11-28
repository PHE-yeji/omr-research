"""Counterfactual source tests for the isolated beam-pitch prototype."""
import copy,hashlib,json,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round20'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_beam_pitch import plan
OUT=ROOT/'round20/pitch-controls';OUT.mkdir(exist_ok=True)
c=ROOT/'round20/first-inference/baseline/page-04';cache=ROOT/'round20/first-inference/page-04';s=json.loads((cache/'augmented-segmentation.json').read_text());b=json.loads((cache/'beam-graph.json').read_text());g=json.loads((cache/'source-events.json').read_text());gray=cv2.imread(str(c/'source.png'),0);u=b['unit'];model=ROOT/'accidental-cnn/experiment3/model.pt'
rows=[];files=[ROOT/'round20/source_beam_pitch.py'];frozen=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in files];(OUT/'frozen.json').write_text(json.dumps(frozen,indent=2))
def run(im,name):
    path=OUT/(name+'.png');cv2.imwrite(str(path),im);r=plan(path,c/'source.musicxml',c/'tokens.json',s,b,g['octave_spans'],model);(OUT/(name+'.json')).write_text(json.dumps(r,indent=2));return r['proposals']
def record(name,expected,actual):
    r={'name':name,'expected':expected,'actual':actual,'pass':expected==actual,'actual_source_pixels':True,'reference_used':False};rows.append(r);(OUT/'results.json').write_text(json.dumps({'results':rows,'all_pass':all(r['pass']for r in rows)},indent=2));print(json.dumps(r),flush=True)
original=run(gray,'original');record('independent-source-pitch-proposals',2,len(original));p=original[0];head=p['head_id'];x,y=p['center'];beam=b['beams'][p['beam_id']]
im=gray.copy();cv2.ellipse(im,(round(x),round(y)),(round(.7*u),round(.45*u)),0,0,360,255,-1);record('erase-actual-head-refuses-that-pitch',False,any(r['head_id']==head for r in run(im,'erase-head')))
im=gray.copy()
for stroke in p['geometry']['evidence']['ledger_strokes']:
    yy=round(stroke['y']);cv2.rectangle(im,(round(x-.8*u),yy-3),(round(x+.8*u),yy+3),255,-1)
record('erase-ledger-anchor-refuses-that-pitch',False,any(r['head_id']==head for r in run(im,'erase-ledger')))
im=gray.copy();a=next(a for a in beam['attacks']if head in a['head_ids']);sx=round(a['stem_x']);by=beam['slope']*sx+beam['intercept'];lo,hi=sorted([y,by]);im[round(lo+.3*(hi-lo)):round(lo+.7*(hi-lo)),sx-3:sx+4]=255
record('erase-stem-refuses-that-pitch',False,any(r['head_id']==head for r in run(im,'erase-stem')))
im=gray.copy();x1,x2=beam['x_start'],beam['x_end'];cv2.line(im,(round(x1),round(beam['slope']*x1+beam['intercept'])),(round(x2),round(beam['slope']*x2+beam['intercept'])),255,round(2*u))
record('erase-beam-refuses-that-pitch',False,any(r['head_id']==head for r in run(im,'erase-beam')))
record('prototype-code-frozen',True,all(hashlib.sha256(Path(r['path']).read_bytes()).hexdigest()==r['sha256']for r in frozen))
