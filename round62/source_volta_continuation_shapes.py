"""Complete printed ending labels and continuous horizontal bracket bodies."""
import functools,math,sys
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from tuplet_digits import normalize
from octave_lines import staff_lines
from source_paired_clock import physical_bars

@functools.lru_cache(maxsize=1)
def templates():
 rows=[]
 for name in ['times.ttf','timesbd.ttf','timesi.ttf','timesbi.ttf']:
  path=Path('C:/Windows/Fonts')/name
  if not path.exists():continue
  font=ImageFont.truetype(str(path),110)
  for text in [str(n)for n in range(1,10)]+[f'({n})'for n in range(1,10)]+list('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ')+[f'({v})'for v in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ']:
   im=Image.new('L',(400,220),255);box=font.getbbox(text);ImageDraw.Draw(im).text((20-box[0],20-box[1]),text,font=font,fill=0);raw=(np.asarray(im)<130).astype('uint8');yy,xx=np.where(raw);a=normalize(raw)
   rows.append({'text':text,'font':name,'ink':a,'aspect':float((xx.max()-xx.min()+1)/(yy.max()-yy.min()+1)),'dt':cv2.distanceTransform(1-a,cv2.DIST_L2,3)})
 return rows

def label(raw):
 yy,xx=np.where(raw)
 if not len(xx):return {'accepted':False,'reason':'no_complete_label'}
 aspect=float((xx.max()-xx.min()+1)/(yy.max()-yy.min()+1));a=normalize(raw);dt=cv2.distanceTransform(1-a,cv2.DIST_L2,3);best={}
 for t in templates():
  b=t['ink'];distance=float((t['dt'][a>0].mean()+dt[b>0].mean())/2);iou=float(np.sum((a>0)&(b>0))/max(1,np.sum((a>0)|(b>0))));r={'text':t['text'],'font':t['font'],'distance':distance,'iou':iou,'aspect_error':abs(math.log(aspect/t['aspect'])),'score':distance+2*(1-iou)}
  if r['text']not in best or r['score']<best[r['text']]['score']:best[r['text']]=r
 rr=sorted(best.values(),key=lambda r:r['score']);top=rr[0];margin=rr[1]['score']-top['score'];numeric=top['text'].strip('()').isdigit();accepted=numeric and top['distance']<1.6 and top['iou']>.5 and top['aspect_error']<.25 and margin>.25
 return {**top,'margin':margin,'accepted':accepted,'number':top['text'].strip('()')if accepted else None,'parenthesized':top['text'].startswith('('),'alternatives':rr[:5],'generic_fonts_only':True,'whole_label_read_before_number_comparison':True}

def read(gray,upper,lower):
 left=min(p['source_lines'][0][0]for p in upper['points']);right=max(p['source_lines'][0][0]for p in upper['points']);mid=(left+right)/2;u=float(np.mean(np.diff(staff_lines(upper,mid))));top=min(staff_lines(upper,left)[0],staff_lines(upper,right)[0]);ya,yb=round(max(0,top-7*u)),round(top-.4*u);xa,xb=max(0,round(left-u)),min(gray.shape[1],round(right+u))
 ink=(gray[ya:yb,xa:xb]<150).astype('uint8')*255;hh=cv2.morphologyEx(ink,cv2.MORPH_OPEN,np.ones((1,max(5,round(4*u))|1),np.uint8));_,_,stats,_=cv2.connectedComponentsWithStats(hh);rows=[]
 rawbars=physical_bars(gray,upper,lower,mid,u);bars=[]
 for b in rawbars:
  x,y,w,h=b['source_box']
  if bars and x-bars[-1]['max_x']<1.3*u:bars[-1]['members'].append(b);bars[-1]['max_x']=x+w-1
  else:bars.append({'min_x':x,'max_x':x+w-1,'members':[b]})
 for xx,yy,w,h,area in stats[1:]:
  x,y,w,h,area=map(int,[xx+xa,yy+ya,w,h,area]);end=x+w-1
  if not w>6*u or not h<.3*u:continue
  support=np.any(gray[max(0,y-1):y+h+1,x:end+1]<150,axis=0).astype(float)
  def hook(cx):
   patch=gray[y+max(2,h):round(y+1.3*u),max(0,round(cx-.12*u)):round(cx+.12*u)+1]
   return float(np.max(np.mean(patch<150,axis=0)))if patch.size else 0
  # Every connected piece below the bracket start belongs to the label;
  # isolated dots are not silently erased to make a digit fit.
  lx,rx=max(0,round(x+.15*u)),min(gray.shape[1],round(x+4*u));ty,by=y+max(2,h),round(y+2.5*u);glyph=(gray[ty:by,lx:rx]<150).astype('uint8');_,ll,boxes,_=cv2.connectedComponentsWithStats(glyph);members=[]
  for k,(a,b,ww,hh,aa)in enumerate(boxes[1:],1):
   if aa>=3 and b<2*u and ww<3.5*u and hh<2.4*u:members.append(k)
  raw=np.isin(ll,members).astype('uint8');cl=label(raw);bounds=[]
  if raw.any():
   gy,gx=np.where(raw);bounds=[int(lx+gx.min()),int(ty+gy.min()),int(gx.max()-gx.min()+1),int(gy.max()-gy.min()+1)]
  rows.append({'box':[x,y,w,h],'label_box':bounds,'label':cl,'left_hook_support':hook(x),'right_hook_support':hook(end),'minimum_continuous_ink_support':float(support.min()),'source_line_continuous':bool(np.all(support>.5)),'unit':u,'left':float(left),'right':float(right),'source_bar_boundaries':bars,'reference_used':False})
 return {'rows':rows,'bars':bars,'unit':u,'left':float(left),'right':float(right)}
