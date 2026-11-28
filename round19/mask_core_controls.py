"""Actual image ablation; same cached neural mask cannot invent erased heads."""
import copy,hashlib,json,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round19'))
from mask_head_cores import augment
OUT=ROOT/'round19/mask-core-controls';OUT.mkdir(exist_ok=True)
folder=ROOT/'round18/op27-full-entry';c=folder/'baseline/page-05';cache=folder/'page-05';s=json.loads((cache/'augmented-segmentation.json').read_text());gray=cv2.imread(str(c/'source.png'),0)
base=augment(gray,s,cache/'masks');rows=[]
def record(name,expected,actual):
    r={'name':name,'expected':expected,'actual':actual,'pass':expected==actual,'actual_pixels':True,'reference_used':False};rows.append(r);print(json.dumps(r),flush=True)
    (OUT/'results.json').write_text(json.dumps({'results':rows,'all_pass':all(v['pass']for v in rows)},indent=2))
files=[ROOT/'round19/mask_head_cores.py'];frozen=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in files];(OUT/'frozen.json').write_text(json.dumps(frozen,indent=2))
record('malformed-source-centers-actually-blank',True,all(r['actual_core_ink']<.3 for r in base['mask_core_recovery']['removed_invalid_heads']))
for i,h in enumerate(base['mask_core_recovery']['added_heads']):
    x,y=h['center'];im=gray.copy();cv2.ellipse(im,(round(x),round(y)),(16,12),0,0,360,255,-1)
    r=augment(im,s,cache/'masks');cv2.imwrite(str(OUT/f'erase-head-{i}.png'),im)
    still=any(abs(v['center'][0]-x)<8 and abs(v['center'][1]-y)<8 for v in r['mask_core_recovery']['added_heads'])
    record(f'erase-actual-head-{i}-withdraws-recovery',False,still)
# Same model grid, source offset translated; mask pixels are deliberately
# unchanged and mapping origin/staff/head coordinates move together.
dx,dy=37,23;ss=copy.deepcopy(s);im=cv2.copyMakeBorder(gray,dy,0,dx,0,cv2.BORDER_CONSTANT,value=255);masks=OUT/'translated-mask';masks.mkdir(exist_ok=True)
import shutil
shutil.copy2(cache/'masks/notehead.png',masks/'notehead.png');mp=json.loads((cache/'masks/mapping.json').read_text());mp['origin']=[mp['origin'][0]+dx,mp['origin'][1]+dy];(masks/'mapping.json').write_text(json.dumps(mp))
for h in ss['heads']:h['center']=[h['center'][0]+dx,h['center'][1]+dy]
for staff in ss['staffs']:
    for p in staff['points']:p['source_lines']=[[x+dx,y+dy]for x,y in p['source_lines']]
rr=augment(im,ss,masks);normalized=[[round(h['center'][0]-dx,5),round(h['center'][1]-dy,5)]for h in rr['mask_core_recovery']['added_heads']]
record('source-translation-preserves-core-identities',[[round(v,5)for v in h['center']]for h in base['mask_core_recovery']['added_heads']],normalized)
record('owning-source-frozen',True,all(hashlib.sha256(Path(r['path']).read_bytes()).hexdigest()==r['sha256']for r in frozen))
