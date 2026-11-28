import copy,json,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round27'))
from arpeggio_notation_prototype import plan,apply
C=ROOT/'round20/first-inference/baseline/page-04';CACHE=ROOT/'round20/first-inference/page-04';OUT=ROOT/'round27/arpeggio-controls';OUT.mkdir(exist_ok=True);s=json.loads((CACHE/'augmented-segmentation.json').read_text());b=json.loads((CACHE/'beam-graph.json').read_text());sp=json.loads((CACHE/'source-events.json').read_text())['octave_spans'];g=cv2.imread(str(C/'source.png'),0);u=b['unit'];p=plan(C/'source.png',C/'source.musicxml',C/'tokens.json',s,b,sp);assert len(p['proposals'])==1;pr=p['proposals'][0];bb=pr['actual_wavy_line']['source_box'];x,y,w,h=bb;rows=[]
def check(name,mutate,expected):
    im=g.copy();mutate(im);file=OUT/(name+'.png');cv2.imwrite(str(file),im);q=plan(file,C/'source.musicxml',C/'tokens.json',s,b,sp);actual=bool(q['proposals']);rows.append({'name':name,'pass':actual==expected,'expected':expected,'actual':actual})
check('actual-source',lambda im:None,True)
check('erase-wavy-line',lambda im:cv2.rectangle(im,(x,y),(x+w,y+h),255,-1),False)
def straight(im):cv2.rectangle(im,(x,y),(x+w,y+h),255,-1);cv2.line(im,(x+w//2,y),(x+w//2,y+h),0,3)
check('replace-by-straight-line',straight,False)
check('erase-middle-wave',lambda im:cv2.rectangle(im,(x,y+h//2-round(.6*u)),(x+w,y+h//2+round(.6*u)),255,-1),False)
for j,hid in enumerate(pr['head_ids']):
    hx,hy=s['heads'][hid]['center'];check('erase-chord-head-'+str(j),lambda im,hx=hx,hy=hy:cv2.rectangle(im,(round(hx-.65*u),round(hy-.35*u)),(round(hx+.65*u),round(hy+.35*u)),255,-1),False)
ss=pr['source_stems']['actual_shared_stems'][0];hy=max(s['heads'][hid]['center'][1]for hid in pr['head_ids']);mid=(hy+ss['free_y'])/2;check('break-shared-stem',lambda im:cv2.rectangle(im,(round(ss['x']-.18*u),round(mid-.3*u)),(round(ss['x']+.18*u),round(mid+.3*u)),255,-1),False)
candidate=ROOT/'round27/clock-v1/candidate.musicxml';a=apply(json.loads(json.dumps(p)),candidate,OUT/'replayed.musicxml');rows.append({'name':'serialized-plan-replay','pass':(OUT/'replayed.musicxml').read_bytes()==(ROOT/'round27/arpeggio-prototype/candidate.musicxml').read_bytes()});a=apply(p,OUT/'replayed.musicxml',OUT/'reapplied.musicxml');rows.append({'name':'existing-complete-arpeggio-preserved','pass':not a['changes']and(OUT/'replayed.musicxml').read_bytes()==(OUT/'reapplied.musicxml').read_bytes()})
result={'tests':rows,'passed':sum(r['pass']for r in rows),'total':len(rows),'all_passed':all(r['pass']for r in rows),'prototype_only':True,'reference_used':False};(OUT/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));assert result['all_passed']
