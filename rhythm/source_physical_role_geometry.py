"""Source-only opposite-stem lobes and missed short-rail hypotheses."""
import copy,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
import cv2,numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks
from source_backbone_values import stem
from source_clock import head_ink
from source_polyphonic_clock import read_value
from source_continuous_stacks import read as rails
from source_chord_lobes import augment
from beam_graph import detect,physical_line
from beam_groups import consolidate
from octave_lines import staff_lines

def opposite_lobes(gray,seg,u):
    result=copy.deepcopy(seg);replaced=set();added=[];evidence=[]
    for hi,h in enumerate(seg['heads']):
        x,y=h['center'];w,hh=h['size']
        if not .6*u<w<1.8*u or not 1.3*u<hh<2.8*u:continue
        xa,xb=max(0,round(x-.95*u)),min(gray.shape[1],round(x+.95*u));ya,yb=max(0,round(y-.8*hh-.25*u)),min(gray.shape[0],round(y+.8*hh+.25*u));lx,rx=max(0,round(x-4*u)),min(gray.shape[1],round(x+4*u));ink=(gray[ya:yb,lx:rx]<140).astype('uint8')*255
        horizontal=cv2.morphologyEx(ink,cv2.MORPH_OPEN,np.ones((1,round(1.7*u)),np.uint8));thin=np.zeros_like(horizontal)
        _,labels,stats,_=cv2.connectedComponentsWithStats(horizontal)
        for label,box in enumerate(stats[1:],1):
            xx,yy,ww,hhh,area=map(int,box)
            if hhh<=.2*u and ww>=1.7*u:thin[labels==label]=255
        clean=cv2.subtract(ink,thin)[:,xa-lx:xb-lx]>0;profile=gaussian_filter1d(clean.sum(1).astype(float),max(1,.09*u));peaks,_=find_peaks(profile,distance=round(.7*u),prominence=max(2,.1*profile.max()));peaks=[int(p)for p in peaks if profile[p]>.65*u]
        if len(peaks)!=2:continue
        lobes=[]
        for j,p in enumerate(peaks):
            start=max(0,round(p-.32*u));stop=min(clean.shape[0],round((p+peaks[j+1])/2+.2*u)if j+1<len(peaks)else round(p+.9*u));weights=np.maximum(0,clean[start:stop].sum(1)-.15*u)
            if not weights.sum():break
            cy=ya+float(np.average(np.arange(start,stop),weights=weights));band=clean[max(0,p-round(.18*u)):min(len(clean),p+round(.18*u)+1)];xx=np.flatnonzero(band.sum(0)>=band.sum(0).max()*.6)
            if xx.size<.55*u:break
            cx=xa+float(xx.mean());head={'center':[cx,cy],'size':[float(xx.size),.65*u],'source':'actual_opposite_stem_ink_lobe'}
            if not head_ink(gray,{'head':head},u)['accepted']:break
            stems=[s for up in [True,False]if(s:=stem(gray,head,u,up))is not None]
            if len(stems)!=1:break
            lobes.append({'head':head,'stem':stems[0]})
        if len(lobes)!=2 or {r['stem']['direction']for r in lobes}!={'up','down'}:continue
        if not .65*u<abs(lobes[0]['head']['center'][1]-lobes[1]['head']['center'][1])<1.6*u:continue
        replaced.add(hi);added.extend(r['head']for r in lobes);evidence.append({'old_head_id':hi,'source_box':[xa,ya,xb-xa,yb-ya],'actual_lobes_and_opposite_stems':lobes,'thin_horizontal_policy':'independently long at least1.7spaces and at most0.2spaces thick','expected_notes_used':False})
    result['heads']=[h for i,h in enumerate(result['heads'])if i not in replaced]+added;result['opposite_lobe_evidence']=evidence;return result

def geometry(image,seg,unit):
    gray=cv2.imread(str(image),0);local=augment(gray,opposite_lobes(gray,seg,unit),unit);fresh=consolidate(gray,detect(gray,local));owned={h for b in fresh['beams']if b['attack_count']>=2 for a in b['attacks']for h in a['head_ids']};candidates=[]
    for hid,h in enumerate(local['heads']):
        if hid in owned or max(h['size'])<.8*unit or not head_ink(gray,{'head':h},unit)['accepted']:continue
        x,y=h['center'];si=min(range(len(local['staffs'])),key=lambda k:abs(np.mean(staff_lines(local['staffs'][k],x))-y));v=read_value(gray,h,local['staffs'][si],unit)
        if v is None or v['dots']or v['type']not in ['eighth','16th','quarter']:continue
        candidates.append({'head_id':hid,'head':h,'value':v,'staff_index':si})
    extras=[]
    for a in candidates:
        for b in candidates:
            if a['staff_index']!=b['staff_index']or a['value']['up']!=b['value']['up']:continue
            x1=a['value']['stem']['x'];x2=b['value']['stem']['x']
            if not 2*unit<x2-x1<12*unit:continue
            y1=a['value']['stem']['free_y'];y2=b['value']['stem']['free_y']
            if abs((y2-y1)/(x2-x1))>.5:continue
            rail=physical_line((gray<130).astype('uint8')*255,[x1,y1,x2,y2],unit)
            if rail is None:continue
            rr=[r for r in candidates if r['staff_index']==a['staff_index']and r['value']['up']==a['value']['up']and rail['x_start']-.3*unit<=r['value']['stem']['x']<=rail['x_end']+.3*unit and abs(rail['slope']*r['value']['stem']['x']+rail['intercept']-r['value']['stem']['free_y'])<.5*unit]
            if len(rr)<3:continue
            rr.sort(key=lambda r:r['value']['stem']['x']);beam={**rail,'id':len(fresh['beams'])+len(extras),'attacks':[{'stem_x':r['value']['stem']['x'],'head_ids':[r['head_id']],'heads':[{'head_id':r['head_id'],'head_center':r['head']['center'],'stem_x':r['value']['stem']['x'],'stem_direction':'up'if r['value']['up']else'down'}]}for r in rr],'attack_count':len(rr),'heads':len(rr),'stem_tip_fallback':True}
            proof=rails(gray,beam,unit)
            if proof is not None and proof['count']==1:extras.append(beam)
    unique={tuple(a['head_ids'][0]for a in b['attacks']):b for b in extras}
    fresh['beams'].extend(unique.values());return {'gray':gray,'segmentation':local,'beams':fresh,'fallback_beams':list(unique.values())}
