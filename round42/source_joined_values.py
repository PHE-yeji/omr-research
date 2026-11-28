"""Read a complete actual vertical stroke from its physical body join.

The old centroid-to-tip reader is unchanged; fallback requires a strictly
connected source run of the SAME minimum2.4spaces beginning inside the real
head, a unique direction, no beams/flags and independent end-ink exclusion.
No source measure, expected rhythm or reference supplies a value.
"""
import cv2,numpy as np
from PIL import Image,ImageDraw
from source_backbone_values import stem as old_stem
from source_clock import head_ink
from source_flag_anchored import fonts
from source_alternating_clock import source_dots
from sloped_stacks import read as stack
from octave_lines import staff_lines

def stem(gray,head,u,up):
    from beam_graph import runs
    if old_stem(gray,head,u,up)is not None:return None
    cx,cy=head['center'];w,h=head['size'];side=1 if up else -1;choices=[]
    ya,yb=max(0,round(cy-12*u if up else cy-h)),min(gray.shape[0],round(cy+h if up else cy+12*u)+1)
    for x in range(round(cx+side*w/2-.24*u),round(cx+side*w/2+.24*u)+1):
        if not 1<=x<gray.shape[1]-1:continue
        ink=np.any(gray[ya:yb,x-1:x+2]<120,axis=1)
        for a,b in runs(ink):
            top,bottom=ya+a,ya+b-1;join=bottom if up else top;tip=top if up else bottom;length=b-a
            if abs(join-cy)>.65*h or not 2.4*u<length<11.8*u:continue
            if not (tip<cy-h if up else tip>cy+h):continue
            if side*(x-cx)<.25*u:continue
            choices.append({'x':float(x),'head_y':cy,'free_y':float(tip),'length_spaces':length/u,'direction':'up'if up else'down','actual_run':[int(top),int(bottom)],'actual_body_join_y':int(join),'actual_connected_pixels':int(length),'measured_from_actual_ink_join_not_segmentation_centroid':True,'minimum_spaces_unchanged':2.4,'strictly_connected_no_gap_fill':True})
    if not choices:return None
    longest=max(r['actual_connected_pixels']for r in choices);near=[r for r in choices if r['actual_connected_pixels']>=longest-.15*u];near.sort(key=lambda r:r['x']);return near[len(near)//2]

def flag_competition(gray,head,staff,u,ss):
    cx,fy,hy=ss['x'],ss['free_y'],ss['head_y'];up=ss['direction']=='up';xa,xb=round(cx-.2*u),round(cx+2*u);ya,yb=(round(fy-.3*u),round(hy-.45*u))if up else(round(hy+.45*u),round(fy+.3*u))
    if min(xa,ya)<0 or xb>gray.shape[1]or yb>gray.shape[0]or yb<=ya:return None
    actual=(gray[ya:yb,xa:xb]<140).astype('uint8');mask=np.ones_like(actual)
    for col in range(actual.shape[1]):
        for sy in staff_lines(staff,xa+col):
            lo,hi=max(0,round(sy-.12*u)-ya),min(len(mask),round(sy+.12*u)+1-ya)
            if hi>lo:mask[lo:hi,col]=0
    lo,hi=max(0,round(cx-.16*u)-xa),min(mask.shape[1],round(cx+.16*u)+1-xa)
    if hi>lo:mask[:,lo:hi]=0
    if mask.mean()<.5:return None
    observed=actual*mask;best={}
    for name,font in fonts(round(u,1)):
        for level in [1,2,3,4]:
            ch=chr(0xe240+2*(level-1)+(0 if up else 1))
            for dx in range(-round(.15*u),round(.15*u)+1):
                for dy in range(-round(.22*u),round(.22*u)+1):
                    im=Image.new('L',(xb-xa,yb-ya),255);ImageDraw.Draw(im).text((cx-xa+dx,fy-ya+dy),ch,font=font,fill=0,anchor='ls');wanted=(np.asarray(im)<140).astype('uint8')*mask;inter=int(np.sum((wanted>0)&(observed>0)));iou=inter/max(1,int(np.sum((wanted>0)|(observed>0))));r={'level':level,'font':name,'iou':float(iou),'dx':dx,'dy':dy}
                    if level not in best or iou>best[level]['iou']:best[level]=r
    ranks=sorted(best.values(),key=lambda r:r['iou'],reverse=True);margin=ranks[0]['iou']-ranks[1]['iou']
    return {'best':ranks[0],'class_margin':margin,'accepted_flag':ranks[0]['iou']>.55 and margin>.12,'scores':ranks,'visible_fraction':float(mask.mean()),'source_box':[xa,ya,xb-xa,yb-ya],'generic_fonts_only':True,'reference_used':False}

def read(gray,head,staff,u):
    if not head_ink(gray,{'head':head},u)['accepted']:return None
    # A separate ordinary physical stem on either side forbids this narrow
    # fallback. A two-stem body needs the independent shared-role rule.
    if any(old_stem(gray,head,u,up)is not None for up in [True,False]):return None
    choices=[s for up in [True,False]if(s:=stem(gray,head,u,up))is not None]
    if len(choices)!=1:return None
    ss=choices[0];x,fy,hy=ss['x'],ss['free_y'],ss['head_y'];up=ss['direction']=='up';strokes=stack(gray,x,fy,0,u)
    if strokes['count']:return None
    flags=flag_competition(gray,head,staff,u,ss)
    if flags is None or flags['accepted_flag']:return None
    xa,xb=round(x-2*u),round(x+2*u);ya,yb=(round(fy-.35*u),round(min(fy+3.3*u,hy-.5*u)))if up else(round(max(fy-3.3*u,hy+.5*u)),round(fy+.35*u))
    if min(xa,ya)<0 or xb>gray.shape[1]or yb>gray.shape[0]or yb<=ya:return None
    ink=(gray[ya:yb,xa:xb]<140).astype('uint8');valid=np.ones_like(ink)
    for col in range(ink.shape[1]):
        for sy in staff_lines(staff,xa+col):
            lo,hi=max(0,round(sy-.12*u)-ya),min(len(ink),round(sy+.12*u)+1-ya)
            if hi>lo:valid[lo:hi,col]=0
    a,b=max(0,round(x-.23*u)-xa),min(ink.shape[1],round(x+.23*u)+1-xa)
    if b>a:valid[:,a:b]=0
    if valid.mean()<.5:return None
    ink*=valid;_,labels,boxes,_=cv2.connectedComponentsWithStats(ink);remote=[]
    for i,(xx,yy,w,h,area)in enumerate(boxes[1:],1):
        if area<max(2,.04*u*u):continue
        sy,sx=np.where(labels==i);distance=float(np.hypot(sx+xa-x,sy+ya-fy).min()/u)
        if distance<.7:return None
        remote.append({'box':[int(xa+xx),int(ya+yy),int(w),int(h)],'nearest_origin_spaces':distance})
    dots=source_dots(gray,head,u)
    if dots is None:return None
    return {'type':'quarter','dots':len(dots),'up':up,'stem':ss,'beam_level':0,'joined_stroke_proof':{'actual_joined_run':ss,'flag_competition':flags,'source_end_exclusion_box':[xa,ya,xb-xa,yb-ya],'remote_unattached_ink':remote,'reference_used':False}}
