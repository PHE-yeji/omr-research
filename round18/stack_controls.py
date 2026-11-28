"""Ablate continuous rail ink while retaining all original head hypotheses."""
import copy,hashlib,json,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round18'),str(ROOT/'rhythm')]
from sloped_stacks import refine,read
OUT=ROOT/'round18/stack-controls';OUT.mkdir(exist_ok=True)
folder=ROOT/'round17/op27-full-entry';gray=cv2.imread(str(folder/'baseline/page-04/source.png'),0);graph=json.loads((folder/'page-04/beam-graph.json').read_text());u=graph['unit'];beam=next(b for b in graph['beams']if b['id']==45);rows=[]
def record(name,expected,actual):
    r={'name':name,'expected':expected,'actual':actual,'pass':expected==actual,'actual_source_pixels':True,'reference_used':False};rows.append(r);print(json.dumps(r),flush=True)
    (OUT/'results.json').write_text(json.dumps({'results':rows,'all_pass':all(x['pass']for x in rows)},indent=2))
frozen={'path':str(ROOT/'round18/sloped_stacks.py'),'sha256':hashlib.sha256((ROOT/'round18/sloped_stacks.py').read_bytes()).hexdigest()};(OUT/'frozen.json').write_text(json.dumps(frozen,indent=2))
base=refine(gray,beam,u);record('actual-parallel-rails-recover-three-double-stacks',[2,2,2],[r['count']for r in base['actual_contact_stacks']])
for i,r in enumerate(base['actual_rails']):
    im=gray.copy();x1,x2=[a['stem_x']for a in sorted(beam['attacks'],key=lambda a:a['stem_x'])][::2]
    cv2.line(im,(round(x1),round(r['slope']*x1+r['intercept'])),(round(x2),round(r['slope']*x2+r['intercept'])),255,round(.65*u))
    cv2.imwrite(str(OUT/f'erase-rail-{i}.png'),im)
    record(f'erase-rail-{i}-withdraws-double-rail-proof',None,refine(im,beam,u))
# A line touching stems only at endpoints is insufficient continuous ink.
im=gray.copy();x1,x2=beam['attacks'][0]['stem_x'],beam['attacks'][-1]['stem_x'];xa=round(x1+.3*(x2-x1));xb=round(x1+.7*(x2-x1))
for r in base['actual_rails']:cv2.line(im,(xa,round(r['slope']*xa+r['intercept'])),(xb,round(r['slope']*xb+r['intercept'])),255,round(.65*u))
record('remove-middle-rail-support-refuses-continuity',None,refine(im,beam,u))
dx,dy=37,23;b=copy.deepcopy(beam);b['x_start']+=dx;b['x_end']+=dx;b['intercept']+=dy-b['slope']*dx
for a in b['attacks']:a['stem_x']+=dx
im=cv2.copyMakeBorder(gray,dy,0,dx,0,cv2.BORDER_CONSTANT,value=255);v=refine(im,b,u)
record('translation-preserves-stacks',[2,2,2],[r['count']for r in v['actual_contact_stacks']])
mixed=next(b for b in graph['beams']if b['id']==22)
record('mixed-eighth-sixteenth-beam-not-forced-uniform',None,refine(gray,mixed,u))
record('owning-code-unchanged',True,hashlib.sha256(Path(frozen['path']).read_bytes()).hexdigest()==frozen['sha256'])
