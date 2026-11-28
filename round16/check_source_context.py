"""Development diagnosis and real pixel controls for clef/meter readers."""
import copy,hashlib,json,sys
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round16'))
from meter_reader import detect
from clef_reader import read
import argparse
ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,default=ROOT/'round16/source-context-controls');args=ap.parse_args()
OUT=args.out;OUT.mkdir(exist_ok=True)
results=[]
def record(name,expected,actual,**extra):
    row={'name':name,'expected':expected,'actual':actual,'pass':expected==actual,'actual_source_pixels':True,'reference_used':False,**extra}
    results.append(row);(OUT/'results.json').write_text(json.dumps({'results':results,'all_pass':all(r['pass']for r in results)},indent=2));print(json.dumps(row),flush=True)
def rect(im,b):
    x,y,w,h=b;cv2.rectangle(im,(x-1,y-1),(x+w+1,y+h+1),255,-1)
files=[ROOT/'round16/clef_reader.py',ROOT/'round16/meter_reader.py']
frozen=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in files]
(OUT/'frozen.json').write_text(json.dumps(frozen,indent=2))
c=ROOT/'round16/op27-context-page1/page-01';gray=cv2.imread(str(c/'source.png'),0);seg=json.loads((c/'segmentation.json').read_text())
base=detect(gray,seg);v=base['accepted'][0];summary=lambda rr:[(r['staff_index'],r['numerator'],r['denominator'])for r in rr['accepted']]
record('first-page-actual-numeric-meter',[(0,6,8)],summary(base))
for half in ['upper','lower']:
    im=gray.copy();rect(im,v[half]['box']);cv2.imwrite(str(OUT/('erase-meter-'+half+'.png')),im)
    rr=detect(im,seg);record('erase-meter-'+half+'-withdraws-pair',False,any(r['staff_index']==v['staff_index']for r in rr['accepted']))
dx,dy=37,23;im=cv2.copyMakeBorder(gray,dy,0,dx,0,cv2.BORDER_CONSTANT,value=255);s=copy.deepcopy(seg)
for staff in s['staffs']:
    for p in staff['points']:p['source_lines']=[[x+dx,y+dy]for x,y in p['source_lines']]
record('meter-translation-invariance',summary(base),summary(detect(im,s)))
probes=json.loads((ROOT/'round16/clef-probes/probes.json').read_text());p=next(p for p in probes if p['case']=='rhapsody'and p['token']['token_index']==242)
im=cv2.imread(str(ROOT/'round5/rhapsody-test/baseline/page-05/source.png'),0);point=p['token']['image_coordinates'];lines=p['staff_lines'];before=read(im,point,lines)
record('actual-mid-system-treble-clef',('G',2,True),(before['sign'],before['line'],before['accepted']))
erased=im.copy();erased[1050:1147,1811:1871]=255;cv2.imwrite(str(OUT/'erase-original-failed-clef.png'),erased);after=read(erased,point,lines)
record('historically-failed-clef-erasure-now-rejected',False,after['accepted'],diagnostic=after)
shifted=cv2.copyMakeBorder(im,dy,0,dx,0,cv2.BORDER_CONSTANT,value=255);v=read(shifted,[point[0]+dx,point[1]+dy],[y+dy for y in lines])
record('clef-translation-invariance',(before['sign'],before['line'],before['accepted']),(v['sign'],v['line'],v['accepted']))
# Search a note cluster without a clef at the same staff location.
v=read(im,[point[0]+100,point[1]],lines)
record('nearby-note-ink-is-not-clef',False,v['accepted'],diagnostic=v)
record('prototype-files-frozen',True,all(hashlib.sha256(Path(r['path']).read_bytes()).hexdigest()==r['sha256']for r in frozen))
