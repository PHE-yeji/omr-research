"""Read touching hollow/filled bodies from physical-size generic glyphs.

Search is over actual tall segmentation blobs, not model pitch or expected
note count. Both independently fitted bodies and their opposite physical
stems are mandatory; the existing segmentation is never mutated in place.
"""
import copy,functools,hashlib
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
from source_backbone_values import stem
from source_shared_clock import open_value,physical_roles
from source_clock import head_ink
from octave_lines import staff_lines
ROOT=Path(__file__).resolve().parents[1]
@functools.lru_cache(maxsize=16)
def templates(unit):
    out=[]
    for name in ['Bravura.otf','Leland.otf']:
        f=ImageFont.truetype(str(ROOT/'accidental-cnn/fonts'/name),round(4*unit))
        for code,kind in [(0xe0a3,'half'),(0xe0a4,'filled')]:
            im=Image.new('L',(120,120),255);ImageDraw.Draw(im).text((30,60),chr(code),font=f,fill=0,anchor='ls');a=np.asarray(im)<140;yy,xx=np.where(a);a=a[yy.min():yy.max()+1,xx.min():xx.max()+1].astype('uint8');out.append({'kind':kind,'font':name,'ink':a})
    return out
def fit(gray,blob,staff,u):
    x,y=blob['center'];w,h=blob['size'];rows=[];bank=templates(round(u,1));mw=max(t['ink'].shape[1]for t in bank);mh=max(t['ink'].shape[0]for t in bank)
    xa,xb=max(0,round(x-.7*u)-mw),min(gray.shape[1],round(x+.7*u)+mw+1);ya,yb=max(0,round(y-.85*h)-mh),min(gray.shape[0],round(y+.85*h)+mh+1);actual=(gray[ya:yb,xa:xb]<140).astype('float32');mask=np.ones_like(actual)
    for col in range(mask.shape[1]):
        for sy in staff_lines(staff,xa+col):
            lo,hi=max(0,round(sy-.12*u)-ya),min(mask.shape[0],round(sy+.12*u)+1-ya)
            if hi>lo:mask[lo:hi,col]=0
    observed=actual*mask
    for t in bank:
        a=t['ink'].astype('float32');hh,ww=a.shape
        if hh>observed.shape[0]or ww>observed.shape[1]:continue
        inter=cv2.matchTemplate(observed,a,cv2.TM_CCORR);expected=cv2.matchTemplate(mask,a,cv2.TM_CCORR);count=cv2.matchTemplate(observed,np.ones_like(a),cv2.TM_CCORR);visible=cv2.matchTemplate(mask,np.ones_like(a),cv2.TM_CCORR)/(hh*ww);scores=inter/np.maximum(1,expected+count-inter)
        cy,cx=np.indices(scores.shape);cy=cy+ya+hh//2;cx=cx+xa+ww//2;valid=(visible>=.55)&(cx>=round(x-.7*u))&(cx<=round(x+.7*u))&(cy>=round(y-.85*h))&(cy<=round(y+.85*h));ys,xs=np.where(valid)
        rows.extend({'kind':t['kind'],'font':t['font'],'center':[int(cx[py,px]),int(cy[py,px])],'size':[ww,hh],'iou':float(scores[py,px]),'expected_coverage':float(inter[py,px]/max(1,expected[py,px])),'observed_coverage':float(inter[py,px]/max(1,count[py,px])),'visible_fraction':float(visible[py,px])}for py,px in zip(ys,xs))
    result=[]
    for kind in ['half','filled']:
        candidates=sorted([r for r in rows if r['kind']==kind],key=lambda r:r['iou'],reverse=True)
        if not candidates:return []
        best=candidates[0]
        rival=max((r['iou']for r in rows if r['kind']!=kind and np.hypot(*(np.array(r['center'])-best['center']))<.25*u),default=0)
        margin=best['iou']-rival;result.append({**best,'kind_margin':margin,'accepted':best['iou']>.7 and margin>.12,'generic_fonts_only':True,'physical_scale_preserved':True,'reference_used':False})
    return result
def augment(gray,seg,u):
    result=copy.deepcopy(seg);proofs=[];replaced={}
    for hid,blob in enumerate(seg['heads']):
        w,h=blob['size'];x,y=blob['center']
        if not .5*u<w<1.9*u or not 1.2*u<h<3*u:continue
        si=min(range(len(seg['staffs'])),key=lambda i:abs(np.mean(staff_lines(seg['staffs'][i],x))-y));matches=fit(gray,blob,seg['staffs'][si],u)
        if len(matches)!=2 or not all(r['accepted']for r in matches):continue
        half,filled=matches
        dx=abs(half['center'][0]-filled['center'][0]);dy=abs(half['center'][1]-filled['center'][1])
        if dx>.7*u or not .65*u<dy<1.6*u:continue
        bodies=[]
        for r in matches:
            head={'center':r['center'],'size':r['size'],'source':'generic_hollow_filled_opposite_stem_bodies','original_merged_head_id':hid};ss=[s for up in [True,False]if(s:=stem(gray,head,u,up))is not None]
            if len(ss)!=1:break
            value=open_value(gray,head,u)if r['kind']=='half'else physical_roles(gray,head,seg['staffs'][si],u)
            if not value:break
            bodies.append({'head':head,'physical_value':value,'fit':r,'sole_stem':ss[0]})
        if len(bodies)!=2 or {b['sole_stem']['direction']for b in bodies}!={'up','down'}:continue
        if any(q!=hid and np.hypot(*(np.array(hh['center'])-b['head']['center']))<.6*u for q,hh in enumerate(seg['heads'])for b in bodies):continue
        replaced[hid]=[b['head']for b in bodies];proofs.append({'old_head_id':hid,'staff_index':si,'bodies':bodies,'actual_source_only':True,'expected_notes_used':False})
    heads=[]
    for i,h in enumerate(result['heads']):heads.extend(replaced.get(i,[h]))
    result['heads']=heads;result['mixed_hollow_filled_evidence']=proofs
    result['mixed_lobe_source_pixels_sha256']=hashlib.sha256(gray.tobytes()).hexdigest()
    return result
