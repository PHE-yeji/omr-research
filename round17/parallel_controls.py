"""Counterfactual controls on real source pixels, retaining stale hypotheses."""
import copy,hashlib,json,runpy,sys
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round17'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from tuplet_numbers import detect
from parallel_source_tuplets import plan
ns=runpy.run_path(str(ROOT/'round17/probe_measured_plan.py'))
OUT=ROOT/'round17/parallel-controls';OUT.mkdir(exist_ok=True)
gray=ns['gray'];base={'beams':ns['b'],'notes':ns['notes'],'byhead':ns['byhead'],'stats':ns['stats'],'events':ns['events'],'decoded_attacks':ns['g']['attacks']}
frozen=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in [ROOT/'round17/tuplet_numbers.py',ROOT/'round17/parallel_source_tuplets.py']]
(OUT/'frozen.json').write_text(json.dumps(frozen,indent=2));results=[]
def run(im,params=base):return plan(im,**params,digits=detect(im,params['beams']))
def record(name,expected,actual,**extra):
    row={'name':name,'expected':expected,'actual':actual,'pass':expected==actual,'actual_source_pixels':True,'reference_used':False,**extra};results.append(row)
    (OUT/'results.json').write_text(json.dumps({'results':results,'all_pass':all(r['pass']for r in results)},indent=2));print(json.dumps(row),flush=True)
baseline=run(gray);assert len(baseline['proposals'])==1;p=baseline['proposals'][0];number=p['groups'][0]['digit_evidence'];u=base['beams']['unit']
record('actual-number-and-companion-establish-measured-ratio',(48,12,'1/16'),(p['actual_notes'],p['normal_notes'],p['quarter_duration']))
for i,v in enumerate(number['classification']['components']):
    im=gray.copy();x,y,w,h=v['box'];cv2.rectangle(im,(x-1,y-1),(x+w+1,y+h+1),255,-1)
    cv2.imwrite(str(OUT/f'erase-number-component-{i}.png'),im)
    record(f'erase-number-component-{i}-removes-ratio',0,len(run(im)['proposals']))
# Keep all stale 48-head caches. The actual numeral must still read48 even
# when the cache count is wrong, and the plan must refuse their disagreement.
wrong=copy.deepcopy(base);b=next(b for b in wrong['beams']['beams']if b['id']==p['beam_ids'][0]);b['attack_count']-=1
nn=detect(gray,wrong['beams']);record('printed-count-independent-of-cache-count',48,next(n['classification']['value']for n in nn if n['beam_id']==b['id']))
record('mismatched-source-cache-count-refuses-ratio',0,len(run(gray,wrong)['proposals']))
for side,bid in [('numbered',p['beam_ids'][0]),('companion',p['source_companion_beam_ids'][0])]:
    beam=next(b for b in base['beams']['beams']if b['id']==bid);attack=sorted(beam['attacks'],key=lambda a:a['stem_x'])[len(beam['attacks'])//2];h=attack['heads'][0];hx,hy=h['head_center'];sx=h['stem_x'];by=beam['slope']*sx+beam['intercept']
    im=gray.copy();cv2.ellipse(im,(round(hx),round(hy)),(round(.7*u),round(.45*u)),0,0,360,255,-1);cv2.imwrite(str(OUT/f'erase-{side}-head.png'),im)
    record(f'erase-{side}-head-refuses-ratio',0,len(run(im)['proposals']))
    im=gray.copy();a,b=sorted([hy,by]);cv2.rectangle(im,(round(sx-.3*u),round(a+.35*(b-a))),(round(sx+.3*u),round(a+.65*(b-a))),255,-1);cv2.imwrite(str(OUT/f'erase-{side}-stem.png'),im)
    record(f'erase-{side}-stem-refuses-ratio',0,len(run(im)['proposals']))
    im=gray.copy();x1,x2=beam['x_start'],beam['x_end'];y1=beam['slope']*x1+beam['intercept'];y2=beam['slope']*x2+beam['intercept'];cv2.line(im,(round(x1),round(y1)),(round(x2),round(y2)),255,round(2*u));cv2.imwrite(str(OUT/f'erase-{side}-beam.png'),im)
    record(f'erase-{side}-beam-refuses-ratio',0,len(run(im)['proposals']))
dx,dy=37,23;shifted=copy.deepcopy(base);im=cv2.copyMakeBorder(gray,dy,0,dx,0,cv2.BORDER_CONSTANT,value=255)
for b in shifted['beams']['beams']:
    b['x_start']+=dx;b['x_end']+=dx;b['intercept']+=dy-b['slope']*dx
    for a in b['attacks']:
        a['stem_x']+=dx
        for h in a['heads']:h['head_center']=[h['head_center'][0]+dx,h['head_center'][1]+dy];h['stem_x']+=dx;h['beam_y']+=dy
for n in shifted['notes']:
    if n['token']['image_coordinates'] is not None:n['token']['image_coordinates']=[n['token']['image_coordinates'][0]+dx,n['token']['image_coordinates'][1]+dy]
for a in shifted['decoded_attacks']:
    a['x']+=dx;a['source_rail_y']+=dy
    for h in a['heads']:h['center']=[h['center'][0]+dx,h['center'][1]+dy]
r=run(im,shifted);record('full-image-and-geometry-translation-invariant',[(48,12,'1/16')],[(p['actual_notes'],p['normal_notes'],p['quarter_duration'])for p in r['proposals']])
record('owning-code-frozen',True,all(hashlib.sha256(Path(p['path']).read_bytes()).hexdigest()==p['sha256']for p in frozen))
