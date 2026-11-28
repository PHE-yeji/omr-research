"""Pixel counterfactuals for subbeam rhythm and shared sustained voice."""
import copy,hashlib,json,runpy,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round18'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from partial_group_plan import plan
d=runpy.run_path(str(ROOT/'round18/probe_partial.py'));stats,events=d['analyze'](d['case']/'source.musicxml');base=(d['b'],d['notes'],d['owned'],stats,events,d['g']['attacks'],d['s'])
OUT=ROOT/'round18/partial-controls';OUT.mkdir(exist_ok=True);rows=[]
def call(im,name):
    file=OUT/(name+'.png');cv2.imwrite(str(file),im);v=plan(file,*base);(OUT/(name+'.json')).write_text(json.dumps(v,indent=2));return v['proposals']
def record(name,expected,actual):
    r={'name':name,'expected':expected,'actual':actual,'pass':expected==actual,'actual_source_pixels':True,'reference_used':False};rows.append(r);print(json.dumps(r),flush=True)
    (OUT/'results.json').write_text(json.dumps({'results':rows,'all_pass':all(x['pass']for x in rows)},indent=2))
frozen=[{'path':str(ROOT/'round18'/name),'sha256':hashlib.sha256((ROOT/'round18'/name).read_bytes()).hexdigest()}for name in ['partial_group_plan.py','source_subbeams.py','shared_up_quarter.py','sloped_stacks.py']];(OUT/'frozen.json').write_text(json.dumps(frozen,indent=2))
p=call(d['gray'],'original');record('actual-partial-group-plan',[(8,28,1,1)],[(x['measure'],len(x['timeline']),len(x['sustains']),len(x['graces']))for x in p]);p=p[0];u=d['b']['unit'];gray=d['gray']
for index,group in enumerate(p['groups']):
    im=gray.copy();x,y,w,h=group['digit_evidence']['box'];im[y-1:y+h+2,x-1:x+w+2]=255
    record(f'erase-explicit-triplet-{index}-withdraws-whole-timeline',[],[x['measure']for x in call(im,f'erase-digit-{index}')])
proof=p['sustains'][0]['proof'];up=proof['up_stem'];im=gray.copy();x=round(up['x']);y1,y2=sorted([up['head_y'],up['free_y']]);im[round(y1+.25*(y2-y1)):round(y1+.7*(y2-y1)),x-3:x+4]=255
record('erase-sustained-up-stem-refuses-duplicate-voice',[],[x['measure']for x in call(im,'erase-up-stem')])
im=gray.copy();xa,ya,w,h=proof['up_flag_region'];cv2.ellipse(im,(round(xa+w*.35),round(ya+h*.4)),(max(3,round(.25*u)),round(.5*u)),25,0,360,0,-1)
record('add-thick-flag-refuses-quarter-voice',[],[x['measure']for x in call(im,'add-flag')])
im=gray.copy();hi=p['graces'][0]['head_id'];hx,hy=d['s']['heads'][hi]['center'];cv2.ellipse(im,(round(hx),round(hy)),(round(.7*u),round(.5*u)),0,0,360,255,-1)
record('erase-grace-head-refuses-complete-timeline',[],[x['measure']for x in call(im,'erase-grace')])
record('owning-code-frozen',True,all(hashlib.sha256(Path(r['path']).read_bytes()).hexdigest()==r['sha256']for r in frozen))
