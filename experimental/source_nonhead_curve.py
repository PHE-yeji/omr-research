"""Positively trace a source curve and exclude supported notehead footprints.

This reads original pixels. Only independently measured staff-line strokes
are masked in both source and glyphs. Thin bounding boxes and model omissions
do not establish a nonhead. Missing/ambiguous evidence always refuses.
"""
import cv2,numpy as np
from source_competing_staff_shapes import measured_lines
from source_adjacent_whole import templates

def read(gray,head,staff,unit):
    u=unit;hx,hy=head['center'];ruler=measured_lines(gray,head,staff,u)
    result={'accepted':False,'reference_used':False,'supported_head_families_only':True}
    if ruler is None:return result|{'reason':'unique_actual_ruler_required'}
    bank=templates(round(u,1));mw=max(t['ink'].shape[1]for t in bank);mh=max(t['ink'].shape[0]for t in bank)
    xa=max(0,round(hx-3*u-mw));xb=min(gray.shape[1],round(hx+3*u+mw))
    ya=max(0,round(hy-2*u-mh));yb=min(gray.shape[0],round(hy+2*u+mh))
    raw=(gray[ya:yb,xa:xb]<140).astype(np.uint8);valid=np.ones_like(raw)
    for sy in ruler['lines']:
        lo=max(0,round(sy-.12*u)-ya);hi=min(valid.shape[0],round(sy+.12*u)+1-ya)
        if hi>lo:valid[lo:hi]=0
    ink=raw*valid;_,labels,stats,centres=cv2.connectedComponentsWithStats(ink);curves=[]
    for label,(box,center)in enumerate(zip(stats[1:],centres[1:]),1):
        x,y,w,h,area=map(int,box);cx,cy=center+np.array([xa,ya])
        if not abs(cx-hx)<.7*u or not abs(cy-hy)<.6*u or not 1.5*u<w<12*u or not .2*u<h<2*u:continue
        if x==0 or y==0 or x+w==ink.shape[1]or y+h==ink.shape[0]:continue
        yy,xx=np.where(labels==label);profile=[]
        for px in range(x,x+w):
            ys=np.sort(yy[xx==px])
            if not len(ys)or np.max(np.diff(ys),initial=0)>1.1:break
            profile.append([int(px+xa),float(np.median(ys)+ya),len(ys)])
        if len(profile)!=w:continue
        a=np.asarray(profile);t=(a[:,0]-a[0,0])/(w-1);poly=np.polyfit(t,a[:,1],2)
        if abs(poly[0])<1e-8:continue
        error=float(np.sqrt(np.mean((a[:,1]-np.polyval(poly,t))**2)));vertex=float(-poly[1]/(2*poly[0]));sag=float(abs(poly[0])/4)
        p95=float(np.percentile(a[:,2],95));middle=float(np.median(a[(t>.25)&(t<.75),2]));ends=float(np.median(a[(t<.12)|(t>.88),2]))
        end_thickness=[int(a[0,2]),int(a[-1,2])]
        if not(.25<vertex<.75 and .2*u<sag<1.3*u and error<.1*u and p95<.45*u and ends<=middle and max(end_thickness)<=min(.2*u,.5*middle)):continue
        curves.append({'source_box':[x+xa,y+ya,w,h],'source_ink_pixels':area,'normalized_quadratic':poly.tolist(),'fit_rms_pixels':error,'vertex_fraction':vertex,'bulge_spaces':sag/u,'ridge_thickness95_spaces':p95/u,'median_middle_thickness':middle,'median_end_thickness':ends,'actual_endpoint_thickness_pixels':end_thickness,'both_actual_ends_taper_to_half_middle_or_less':True,'all_actual_component_columns_contiguous':True,'pixel_profile':profile})
    if len(curves)!=1:return result|{'reason':'complete_thin_curve_not_unique','curves':curves}
    ranks={};tested=0;all_templates_tested=True
    for row in bank:
        t=row['ink'];h,w=t.shape
        if h>ink.shape[0]or w>ink.shape[1]:all_templates_tested=False;continue
        match=cv2.matchTemplate(ink.astype(np.float32),t,cv2.TM_CCORR);mass=cv2.matchTemplate(valid.astype(np.float32),t,cv2.TM_CCORR);support=match/np.maximum(1,mass)
        y,x=np.indices(support.shape);cx=x+xa+w//2;cy=y+ya+h//2
        allowed=(abs(cx-hx)<.75*u)&(abs(cy-hy)<.75*u)
        # Every expected placement must retain enough glyph evidence. A
        # heavily occluded supported body is uncertainty, not absent ink.
        if not allowed.any()or np.any(mass[allowed]<.3*t.sum()):all_templates_tested=False;continue
        tested+=int(allowed.sum());support[~allowed]=-1
        _,best,_,loc=cv2.minMaxLoc(support)
        if row['kind']not in ranks or best>ranks[row['kind']]['maximum_source_support']:
            ranks[row['kind']]={k:v for k,v in row.items()if k!='ink'}|{'maximum_source_support':float(best),'source_box':[xa+loc[0],ya+loc[1],w,h],'visible_expected_ink':float(mass[loc[1],loc[0]]),'total_expected_ink':int(t.sum())}
    worst=max(ranks.values(),key=lambda r:r['maximum_source_support'])if ranks else None
    excluded=all_templates_tested and set(ranks)=={'whole','half','filled'}and worst['maximum_source_support']<.8
    proof={'accepted':bool(excluded),'maximum_supported_head_fraction':worst['maximum_source_support']if worst else None,'per_class_worst':list(ranks.values()),'all_supported_templates_competed':all_templates_tested,'tested_placements':tested,'center_error_range_spaces':.75,'minimum_visible_expected_fraction':.3,'threshold':.8,'source_ink_not_erased_except_actual_ruler_strokes':True}
    return result|{'accepted':bool(excluded),'reason':'positive_thin_curve_and_supported_bodies_excluded'if excluded else'supported_body_not_excluded','actual_curve':curves[0],'supported_head_exclusion':proof,'actual_ruler':ruler,'unit':u,'head':head}
