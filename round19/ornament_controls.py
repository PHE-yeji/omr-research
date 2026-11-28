"""Source ablations for unmeasured ornament inventory and sustained anchors."""
import copy,hashlib,json,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round19'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from unmeasured_ornaments import plan
OUT=ROOT/'round19/ornament-controls';OUT.mkdir(exist_ok=True)
c=ROOT/'round18/op27-full-entry/baseline/page-05';s=json.loads((ROOT/'round19/mask-cores-v1/segmentation.json').read_text());g=json.loads((ROOT/'round19/geometry-v1/source-events.json').read_text());b=json.loads((ROOT/'round19/geometry-v1/beam-graph.json').read_text());gray=cv2.imread(str(c/'source.png'),0)
files=[ROOT/'round19'/n for n in ['held_source_note.py','unmeasured_ornaments.py','cue_beam_evidence.py','fingering_rows.py']];frozen=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in files];(OUT/'frozen.json').write_text(json.dumps(frozen,indent=2));rows=[]
def run(im,name):
    file=OUT/(name+'.png');cv2.imwrite(str(file),im);r=plan(file,c/'source.musicxml',c/'tokens.json',s,b,g);(OUT/(name+'.json')).write_text(json.dumps(r,indent=2));return r
def record(name,expected,actual):
    r={'name':name,'expected':expected,'actual':actual,'pass':expected==actual,'actual_source_pixels':True,'reference_used':False};rows.append(r);print(json.dumps(r),flush=True)
    (OUT/'results.json').write_text(json.dumps({'results':rows,'all_pass':all(v['pass']for v in rows)},indent=2))
r=run(gray,'original');p=r['proposals'][0];record('actual-groups-and-ordinary-companion',[(9,9,12)],[(len(q['groups'][0]['head_ids']),len(q['groups'][1]['head_ids']),len(q['companion']))for q in r['proposals']])
held=next(v for v in p['principals']if v['kind']=='held_note')['head'];u=b['unit']
for mode in ['dot','head','stem']:
    im=gray.copy()
    if mode=='dot':x,y,w,h=held['dot']['box'];im[y-1:y+h+2,x-1:x+w+2]=255
    elif mode=='head':x,y=held['center'];cv2.ellipse(im,(round(x),round(y)),(round(.7*u),round(.45*u)),0,0,360,255,-1)
    else:
        st=held['stem'];x=round(st['x']);a,z=sorted([st['head_y'],st['free_y']]);im[round(a+.3*(z-a)):round(a+.65*(z-a)),x-3:x+4]=255
    record('erase-held-'+mode+'-withdraws-layout',0,len(run(im,'erase-held-'+mode)['proposals']))
for label,bid in [('ornament',p['groups'][0]['beam_id']),('companion',p['companion'][0]['beam_id'])]:
    beam=b['beams'][bid];a=beam['attacks'][len(beam['attacks'])//2];h=a['heads'][0];x,y=h['head_center']
    for kind in ['head','stem','beam']:
        im=gray.copy()
        if kind=='head':cv2.ellipse(im,(round(x),round(y)),(round(.7*u),round(.5*u)),0,0,360,255,-1)
        elif kind=='stem':
            sx=round(a['stem_x']);by=beam['slope']*sx+beam['intercept'];lo,hi=sorted([y,by]);im[round(lo+.25*(hi-lo)):round(lo+.7*(hi-lo)),sx-3:sx+4]=255
        else:
            x1,x2=beam['x_start'],beam['x_end'];cv2.line(im,(round(x1),round(beam['slope']*x1+beam['intercept'])),(round(x2),round(beam['slope']*x2+beam['intercept'])),255,round(2*u))
        record('erase-'+label+'-'+kind+'-withdraws-layout',0,len(run(im,'erase-'+label+'-'+kind)['proposals']))
# The previously misread2 may be dismissed only when a real fingering row
# supports the competing interpretation; erase the other row members.
row=p['actual_fingering_rows'][p['groups'][0]['beam_id']];im=gray.copy()
for d in row['digits']:
    if d['box']==[1809,2731,14,19]:continue
    x,y,w,h=d['box'];im[y-1:y+h+2,x-1:x+w+2]=255
record('isolated-remaining-digit-no-longer-dismissed-as-fingering-row',0,len(run(im,'erase-fingering-neighbors')['proposals']))
record('owning-code-frozen',True,all(hashlib.sha256(Path(v['path']).read_bytes()).hexdigest()==v['sha256']for v in frozen))
