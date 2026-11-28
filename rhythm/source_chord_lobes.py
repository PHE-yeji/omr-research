"""Recover filled chord heads from actual scan lobes around merged proposals.

The source determines the number of lobes. Neither notes, pitches nor target
counts enter this image-only proposal stage; source stems must validate later.
"""
import copy
import cv2,numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks

def read(gray,heads,unit):
    seeds={i for i,h in enumerate(heads)if h['size'][1]>=1.2*unit};groups=[]
    while seeds:
        group={seeds.pop()};changed=True
        while changed:
            changed=False
            for i in list(seeds):
                if any(abs(heads[i]['center'][0]-heads[j]['center'][0])<.45*unit and
                       abs(heads[i]['center'][1]-heads[j]['center'][1])<.65*(heads[i]['size'][1]+heads[j]['size'][1])for j in group):
                    group.add(i);seeds.remove(i);changed=True
        groups.append(sorted(group))
    proposals=[]
    for ids in groups:
        x=float(np.median([heads[i]['center'][0]for i in ids]));xa=max(0,round(x-.85*unit));xb=min(gray.shape[1],round(x+.85*unit))
        ya=max(0,round(min(heads[i]['center'][1]-.8*heads[i]['size'][1]for i in ids)-.25*unit));yb=min(gray.shape[0],round(max(heads[i]['center'][1]+.8*heads[i]['size'][1]for i in ids)+.25*unit))
        lx=max(0,round(x-4*unit));rx=min(gray.shape[1],round(x+4*unit));ink=(gray[ya:yb,lx:rx]<150).astype(np.uint8)*255
        lines=cv2.morphologyEx(ink,cv2.MORPH_OPEN,np.ones((1,max(3,round(3*unit))),np.uint8));clean=cv2.subtract(ink,lines)[:,xa-lx:xb-lx]>0
        profile=gaussian_filter1d(clean.sum(axis=1).astype(float),max(1,.09*unit));peaks,props=find_peaks(profile,distance=max(1,round(.7*unit)),prominence=max(2,.1*profile.max()))
        peaks=[int(p)for p in peaks if profile[p]>.65*unit]
        if len(peaks)<2:continue
        lobes=[]
        for j,p in enumerate(peaks):
            start=max(0,round(p-.32*unit));stop=min(clean.shape[0],round((p+peaks[j+1])/2+.2*unit)if j+1<len(peaks)else round(p+.9*unit))
            weights=np.maximum(0,clean[start:stop].sum(axis=1)-.15*unit)
            if not weights.sum():continue
            cy=ya+float(np.average(np.arange(start,stop),weights=weights));band=clean[max(0,p-round(.18*unit)):min(clean.shape[0],p+round(.18*unit)+1)];ww=band.sum(axis=0);xx=np.flatnonzero(ww>=ww.max()*.6)
            if xx.size<.55*unit:continue
            cx=xa+float(np.mean(xx));core=gray[round(cy-.2*unit):round(cy+.2*unit)+1,round(cx-.3*unit):round(cx+.3*unit)+1]
            support=float(np.mean(core<150))if core.size else 0
            if support<.75:continue
            lobes.append({'center':[cx,cy],'size':[float(xx.size),.65*unit],'source':'actual_chord_ink_lobe',
                          'evidence':{'source_box':[xa,ya,xb-xa,yb-ya],'peak_source_y':ya+p,'actual_core_ink':support,'smoothed_head_width':float(profile[p]),'expected_count_used':False}})
        if len(lobes)<2:continue
        # Every original seed must lie inside the recovered vertical cluster.
        if any(not min(h['center'][1]for h in lobes)-.8*unit<=heads[i]['center'][1]<=max(h['center'][1]for h in lobes)+.8*unit for i in ids):continue
        proposals.append({'old_head_ids':ids,'lobes':lobes,'source_box':[xa,ya,xb-xa,yb-ya]})
    return proposals

def augment(gray,segmentation,unit):
    result=copy.deepcopy(segmentation);p=read(gray,result['heads'],unit);replaced={i for g in p for i in g['old_head_ids']}
    result['heads']=[h for i,h in enumerate(result['heads'])if i not in replaced]
    added=[]
    for g in p:
        for h in g['lobes']:
            if any(abs(o['center'][0]-h['center'][0])<.4*unit and abs(o['center'][1]-h['center'][1])<.45*unit for o in result['heads']):continue
            result['heads'].append(h);added.append(h)
    result['chord_lobe_recovery']={'proposals':p,'removed_old_ids':sorted(replaced),'added_heads':added,'beam_redetection_required':True,'reference_used':False}
    return result
