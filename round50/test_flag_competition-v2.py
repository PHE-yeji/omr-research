"""Actual flag plus finite injected-glyph competitor controls, never OMR score."""
import argparse,json,sys,cv2,numpy as np
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];ap=argparse.ArgumentParser();ap.add_argument('--shard',type=int,required=True);a=ap.parse_args();OUT=ROOT/f'round50/flag-controls-v2-{a.shard}';OUT.mkdir(exist_ok=False);sys.path[:0]=[str(ROOT/'round50'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_scaled_flags import read
from source_mixed_lobes import templates
load=lambda p:json.loads(Path(p).read_text());d=load(ROOT/'round50/measure2-inventory.json');r=next(r for r in d['physical_head_inventory']if r['head_id']==270);g=cv2.imread(d['source'],0);seg=load(d['segmentation']);u=d['unit'];staff=seg['staffs'][r['staff_index']];head=r['head'];original=read(g,head,staff,u,True);assert original and original['accepted']and original['level']==1;ss=original['source_stem'];cx,fy=ss['x'],ss['free_y'];xa,ya,w,h=original['source_box'];base=g.copy();wide=(g[ya:ya+h,xa-round(6*u):xa+w+round(6*u)]<140).astype('uint8');horizontal=cv2.morphologyEx(wide,cv2.MORPH_OPEN,np.ones((1,round(6*u)),np.uint8))[:,round(6*u):round(6*u)+w];mask=np.ones((h,w),np.uint8);mask[horizontal>0]=0;mask[:,max(0,round(cx-.16*u)-xa):round(cx+.16*u)-xa+1]=0;region=base[ya:ya+h,xa:xa+w];region[mask>0]=255;records=[]
hf=original['head_fit'];hm=next(q['ink']for q in templates(round(u,1))if q['kind']=='filled'and q['font']==hf['font']);left,top=hf['center'][0]-hm.shape[1]//2,hf['center'][1]-hm.shape[0]//2;lo,hi=max(xa,left),min(xa+w,left+hm.shape[1]);aa,bb=max(ya,top),min(ya+h,top+hm.shape[0])
if hi>lo and bb>aa:base[aa:bb,lo:hi]=np.minimum(base[aa:bb,lo:hi],np.where(hm[aa-top:bb-top,lo-left:hi-left]>0,g[aa:bb,lo:hi],255).astype('uint8'))
def add(name,expected,image):
    p=read(image,head,staff,u,True);accepted=bool(p and p['accepted']);passed=not accepted if expected is None else not accepted or p['level']==expected;records.append({'name':name,'expected':expected,'passed':passed,'accepted':accepted,'level':None if p is None else p['level'],'proof':p});(OUT/'progress.json').write_text(json.dumps(records,indent=2));print(name,passed,accepted,None if p is None else p['level'],flush=True);assert passed,name
add('original_actual_flag',1,g);add('removed_actual_flag_no_false_level',None,base)
index=0
for name in['Bravura.otf','Leland.otf','MScore.otf']:
    for scale in[.75,.9,1.05]:
        font=ImageFont.truetype(str(ROOT/'accidental-cnn/fonts'/name),round(4*u*scale))
        for level in[1,2,3,4]:
            index+=1
            if index%2!=a.shard:continue
            im=Image.fromarray(base);ImageDraw.Draw(im).text((cx,fy),chr(0xe240+2*(level-1)),font=font,fill=0,anchor='ls');add(f'{name}_{scale}_level{level}',level,np.asarray(im))
result={'passed':len(records),'total':len(records),'all_passed':True,'actual_source_control_repeated_per_shard':2,'synthetic_correct_acceptances':sum(r['accepted']for r in records[2:]),'synthetic_abstentions':sum(not r['accepted']for r in records[2:]),'records':records};(OUT/'results.json').write_text(json.dumps(result,indent=2))
