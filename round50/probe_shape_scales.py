import functools,json,sys,cv2,numpy as np
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from octave_lines import staff_lines
from source_backbone_values import stem
load=lambda p:json.loads(Path(p).read_text());d=load(ROOT/'round50/measure2-inventory.json');g=cv2.imread(d['source'],0);seg=load(d['segmentation']);u=d['unit'];out=[]
for hid in[259,264,270,271,242,254]:
    r=next(r for r in d['physical_head_inventory']if r['head_id']==hid);h=r['head'];x,y=h['center'];st=seg['staffs'][r['staff_index']];xa,xb=round(x-1.4*u),round(x+1.4*u);ya,yb=round(y-1.2*u),round(y+1.2*u);actual=(g[ya:yb,xa:xb]<140).astype('float32');mask=np.ones_like(actual)
    wide=(g[ya:yb,max(0,xa-round(4*u)):min(g.shape[1],xb+round(4*u))]<140).astype('uint8');lines=cv2.morphologyEx(wide,cv2.MORPH_OPEN,np.ones((1,round(3*u)),np.uint8));lo=xa-max(0,xa-round(4*u));mask[lines[:,lo:lo+actual.shape[1]]>0]=0
    for up in[True,False]:
        ss=stem(g,h,u,up)
        if ss is None:continue
        # Mask only the connected measured source stem, not a broad lobe.
        low,high=sorted([ss['head_y'],ss['free_y']]);a,b=max(0,round(ss['x']-.1*u)-xa),min(mask.shape[1],round(ss['x']+.1*u)+1-xa);c,e=max(0,round(low)-ya),min(mask.shape[0],round(high)+1-ya)
        if b>a and e>c:mask[c:e,a:b]=0
    observed=actual*mask;rows=[]
    for name in['Bravura.otf','Leland.otf','MScore.otf']:
        for scale in[.65,.7,.75,.8,.85,.9,.95,1,1.05,1.1]:
            font=ImageFont.truetype(str(ROOT/'accidental-cnn/fonts'/name),round(4*u*scale))
            for code,kind in[(0xe0a2,'whole'),(0xe0a3,'half'),(0xe0a4,'filled')]:
                im=Image.new('L',(150,150),255);ImageDraw.Draw(im).text((30,70),chr(code),font=font,fill=0,anchor='ls');a=(np.asarray(im)<140).astype('float32');yy,xx=np.where(a);a=a[yy.min():yy.max()+1,xx.min():xx.max()+1];hh,ww=a.shape
                if hh>observed.shape[0]or ww>observed.shape[1]:continue
                inter=cv2.matchTemplate(observed,a,cv2.TM_CCORR);expected=cv2.matchTemplate(mask,a,cv2.TM_CCORR);count=cv2.matchTemplate(observed,np.ones_like(a),cv2.TM_CCORR);scores=inter/np.maximum(1,expected+count-inter);cy,cx=np.indices(scores.shape);cx+=xa+ww//2;cy+=ya+hh//2;valid=(abs(cx-x)<.35*u)&(abs(cy-y)<.35*u);scores=np.where(valid,scores,-1);py,px=np.unravel_index(scores.argmax(),scores.shape);rows.append({'kind':kind,'font':name,'scale':scale,'iou':float(scores[py,px]),'center':[int(cx[py,px]),int(cy[py,px])],'size':[ww,hh],'observed_coverage':float(inter[py,px]/max(1,count[py,px])),'expected_coverage':float(inter[py,px]/max(1,expected[py,px]))})
    best=[max((q for q in rows if q['kind']==kind),key=lambda q:q['iou'])for kind in['whole','half','filled']];out.append({'head_id':hid,'best_classes':best});print(hid,best)
(ROOT/'round50/shape-scale-probes.json').write_text(json.dumps(out,indent=2))
