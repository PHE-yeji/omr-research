import argparse,copy,json,sys,cv2,numpy as np
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from fontTools.ttLib import TTFont
ROOT=Path(__file__).resolve().parents[1];ap=argparse.ArgumentParser();ap.add_argument('--shard',type=int,required=True);args=ap.parse_args();OUT=ROOT/f'round45/absence-controls-v2-{args.shard}';OUT.mkdir(exist_ok=False);sys.path[:0]=[str(ROOT/'round45'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_proved_rest_absence import read
from source_legacy_glyph_ownership import read as glyphs
from source_glyph_ownership import read as old_glyphs
load=lambda p:json.loads(Path(p).read_text());d=load(ROOT/'round45/initial-source14-inventory.json');seg=load(d['segmentation']);g=cv2.imread(d['image'],0);u=d['unit'];rows=[{'head_id':r['assignment']['head_id'],'head':r['assignment']['head'],'staff':r['model']['staff'],'value':r['source_value'],'physical_staff':seg['staffs'][r['assignment']['staff_index']]}for r in d['rows']];bar=next(r for r in load(ROOT/'round44/next-rest-physical-diagnosis.json')if r['source_label']==14);left,right=[r['x']for r in bar['barlines']];point=load(d['tokens'])[0][411]['image_coordinates'];staff=seg['staffs'][8];attacks=[{'measure':14,'heads':[{'head_id':r['head_id'],'center':r['head']['center'],'staff':r['staff']}for r in rows]}];bounds={r['head_id']:left+.15*u for r in rows};records=[];skipped=[]
def check(image):return read(image,point,staff,u,rows,[],glyphs(image,attacks,u,bounds),left,right)
def record(name,passed,r=None):
 row={'name':name,'passed':bool(passed),'accepted_absence':None if r is None else r['accepted'],'unexplained_ink_pixels':None if r is None else r['unexplained_ink_pixels']};records.append(row);(OUT/'progress.json').write_text(json.dumps({'completed':len(records),'failures':[r for r in records if not r['passed']],'skipped':skipped},indent=2));return row
base=check(g);assert base and base['accepted'];record('actual_original_blank_with_positive_ink_ownership',True,base)
r=read(g,point,staff,u,rows,[],old_glyphs(g,attacks,u,bounds),left,right);record('insufficient_old_font_evidence_abstains',r is None or not r['accepted'],r)
codes={'whole':0xe4e3,'half':0xe4e4,'quarter':0xe4e5,'eighth':0xe4e6,'16th':0xe4e7,'32nd':0xe4e8,'64th':0xe4e9,'128th':0xe4ea,'quarter_old':0xe4f2,'quarter_z':0xe4f6};places=[(-.6,-1),(.6,-1),(-.6,1),(.6,1),(.75,-4.7),(-.5,-3.1)];index=0
for filename in ['Bravura.otf','Leland.otf','MScore.otf']:
 path=ROOT/('round45/fonts'if filename=='MScore.otf'else'accidental-cnn/fonts')/filename;cmap=TTFont(path).getBestCmap()
 for scale in [.85,1,1.15]:
  font=ImageFont.truetype(str(path),round(4*u*scale))
  for kind,code in codes.items():
   if code not in cmap:skipped.append({'reason':'font_does_not_supply_glyph','font':filename,'kind':kind});continue
   box=font.getbbox(chr(code),anchor='ls')
   for dx,dy in places:
    index+=1
    if index%2!=args.shard:continue
    name=f'{filename}_{scale}_{kind}_{dx}_{dy}';im=Image.fromarray(g);cx,cy=point[0]+dx*u,point[1]+dy*u;origin=(cx-(box[0]+box[2])/2,cy-(box[1]+box[3])/2);ImageDraw.Draw(im).text(origin,chr(code),font=font,fill=0,anchor='ls');image=np.asarray(im);xa,ya,w,h=base['source_box'];added=int(np.sum((image[ya:ya+h,xa:xa+w]<140)&(g[ya:ya+h,xa:xa+w]>=140)))
    if added<.06*u*u:skipped.append({'name':name,'reason':'fewer_than_declared_observable_new_source_pixels','added':added});continue
    r=check(image);passed=r is None or not r['accepted'];record(name,passed,r)
    if not passed:im.save(OUT/(name+'.png'));(OUT/(name+'.json')).write_text(json.dumps(r,indent=2))
    if len(records)%15==0:print(json.dumps({'tested':len(records),'failed':sum(not r['passed']for r in records)}),flush=True)
for k in range(2):
 image=g.copy();x,y=rows[k]['head']['center']
 if rows[k]['head_id']!=129:continue
 image[round(y-.7*u):round(y+.7*u),round(x-.8*u):round(x+.8*u)]=255;r=check(image);record('erasing_required_known_head_abstains',r is None or not r['accepted'],r)
result={'passed':sum(r['passed']for r in records),'total':len(records),'all_passed':all(r['passed']for r in records),'records':records,'explicitly_skipped_unobservable_or_missing_font_glyph_cases':skipped,'original_blank_source_case_included_in_each_shard':True};(OUT/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k in ['passed','total','all_passed']}))
