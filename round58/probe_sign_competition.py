import json,sys
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round58'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from accidental_shapes import candidates,normalize
from source_owned_beam_numerals import one_bank
from source_structural_sign_exclusion import templates
from source_competing_staff_shapes import measured_lines
from source_staff_grid_prefix import extend
base=json.loads((ROOT/'round58/page1-role-plan-v10.json').read_text());q=next(q for q in base['proposals']if q['measure']==15);head=next(r for r in q['source_rows']if r['id']=='h144');u=q['unit'];orig=cv2.imread(base['inference_inputs']['image'],0);seg,_=extend(orig,json.loads(Path(base['inference_inputs']['segmentation']).read_text()));out=[]
for label,path in [('actual',base['inference_inputs']['image']),('injected',ROOT/'round58/source-controls-1-v2/m15_printed3_down.png')]:
    g=cv2.imread(str(path),0);cand=candidates(g,head['head']['center'],u);records=[]
    for c in cand:
        x,y,w,h=c['box'];xa,xb=x-5,x+w+5;ya,yb=y-5,y+h+5;a=(g[ya:yb,xa:xb]<140).astype(np.float32);v=np.ones_like(a);ruler=measured_lines(g,head['head'],seg['staffs'][head['staff_index']],u)
        for sy in ruler['lines']:
            lo=max(0,round(sy-.12*u)-ya);hi=min(len(v),round(sy+.12*u)+1-ya)
            if hi>lo:v[lo:hi]=0
        ranks=[]
        for row in templates(round(u,1)):
            t=row['ink'];hh,ww=t.shape
            if hh>a.shape[0]or ww>a.shape[1]:continue
            inter=cv2.matchTemplate(a*v,t,cv2.TM_CCORR);mass=cv2.matchTemplate(v,t,cv2.TM_CCORR);count=cv2.matchTemplate(a*v,np.ones_like(t),cv2.TM_CCORR);score=inter/np.maximum(1,mass+count-inter);_,best,_,loc=cv2.minMaxLoc(score);ranks.append({'kind':row['kind'],'font':row['font'],'scale':row['scale'],'iou':best,'box':[xa+loc[0],ya+loc[1],ww,hh]})
        ranks.sort(key=lambda r:-r['iou']);glyph=normalize((g[y:y+h,x:x+w]<140).astype(np.uint8));da=cv2.distanceTransform(1-glyph,cv2.DIST_L2,3);digits=[]
        for t in one_bank(h):
            ink=t['ink'];d=float((t['distance'][glyph>0].mean()+da[ink>0].mean())/2);iou=float(np.sum((glyph>0)&(ink>0))/max(1,np.sum((glyph>0)|(ink>0))));digits.append({'value':t['value'],'font':t['font'],'distance':d,'iou':iou,'score':d+2*(1-iou)})
        digits.sort(key=lambda r:r['score']);records.append({'candidate':c,'physical_fits':ranks[:12],'best_digit':digits[0]})
    out.append({'label':label,'records':records});print(json.dumps(out[-1],indent=2),flush=True)
(ROOT/'round58/sign-numeral-competition.json').write_text(json.dumps(out,indent=2))
