"""Exclude supported accidental placements using required glyph subregions.

This is a conservative finite glyph/position test, not absence of a detector
hit. Other source ink is never erased. Ties, carries, keys are caller guards.
"""
import functools,hashlib
from source_legacy_accidental_shapes import candidates as actual_signs
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
from octave_lines import staff_lines
from source_consensus_staff_shapes import read as head_fit
from source_mixed_lobes import templates as head_templates
from source_extended_stem import stem
ROOT=Path(__file__).resolve().parents[1]
CODES={'flat':0xe260,'natural':0xe261,'sharp':0xe262,'double_sharp':0xe263,'double_flat':0xe264}
@functools.lru_cache(maxsize=24)
def templates(unit):
    rows=[]
    for fontname in ['Bravura.otf','Leland.otf']:
        for scale in [.8,.85,.9,.95,1,1.05,1.1,1.15,1.2]:
            font=ImageFont.truetype(str(ROOT/'accidental-cnn/fonts'/fontname),round(4*unit*scale))
            for kind,code in CODES.items():
                box=font.getbbox(chr(code),anchor='ls');im=Image.new('L',(180,200),255);ImageDraw.Draw(im).text((30-box[0],40-box[1]),chr(code),font=font,fill=0,anchor='ls');a=np.asarray(im)<140;yy,xx=np.where(a);ink=a[yy.min():yy.max()+1,xx.min():xx.max()+1].astype('float32');rows.append({'kind':kind,'font':fontname,'scale':scale,'ink':ink,'top_from_origin':box[1]+int(yy.min())-40})
    return rows

def read(gray,head,staff,unit,left_boundary,owned_rows=None,owned_signs=None):
    hx,hy=head['center'];bank=templates(round(unit,1));maxw=max(r['ink'].shape[1]for r in bank);maxh=max(r['ink'].shape[0]for r in bank)
    xa=max(0,round(hx-2.5*unit-maxw-2),round(left_boundary+.15*unit));xb=min(gray.shape[1],round(hx-.2*unit)+1);ya=max(0,round(hy-maxh-1));yb=min(gray.shape[0],round(hy+maxh+1));actual=(gray[ya:yb,xa:xb]<140).astype('float32');valid=np.ones_like(actual)
    for col in range(valid.shape[1]):
        for sy in staff_lines(staff,xa+col):
            lo=max(0,round(sy-.12*unit)-ya);hi=min(valid.shape[0],round(sy+.12*unit)+1-ya)
            if hi>lo:valid[lo:hi,col]=0
    fits=[r for r in head_fit(gray,head,staff,unit)if r['accepted']and np.hypot(*(np.array(r['center'])-head['center']))<.35*unit]
    if len(fits)!=1:return None
    hf=fits[0];hm=next(r['ink']for r in head_templates(round(unit,1))if r['font']==hf['font']and r['kind']==hf['kind']);hhy,hhx=hm.shape;hleft=hf['center'][0]-hhx//2;htop=hf['center'][1]-hhy//2
    for py,px in zip(*np.where(hm)):
        yy,xx=htop+int(py)-ya,hleft+int(px)-xa
        if 0<=yy<valid.shape[0]and 0<=xx<valid.shape[1]:valid[yy,xx]=0
    stems=[s for up in [True,False]if(s:=stem(gray,head,unit,up))is not None]
    if len(stems)!=1:return None
    ss=stems[0];low,high=sorted([ss['head_y'],ss['free_y']]);lo,hi=max(0,round(ss['x']-.13*unit)-xa),min(valid.shape[1],round(ss['x']+.13*unit)+1-xa);aa,bb=max(0,round(low)-ya),min(valid.shape[0],round(high)+1-ya)
    if hi>lo and bb>aa:valid[aa:bb,lo:hi]=0
    for line in hf['actual_line_proofs']['proofs']:
        if line['kind']!='actual_lattice_ledger_stroke':continue
        left,right=line['actual_stroke_x_bounds'];lo,hi=max(0,left-xa),min(valid.shape[1],right+1-xa);aa,bb=max(0,round(line['y']-.12*unit)-ya),min(valid.shape[0],round(line['y']+.12*unit)+1-ya)
        if hi>lo and bb>aa:valid[aa:bb,lo:hi]=0
    peer_proofs=[]
    for r in owned_rows or []:
        if r['head']==head:continue
        px,py=r['head']['center']
        if not xa-unit<px<xb+unit or not ya-unit<py<yb+unit:continue
        fits=[f for f in head_fit(gray,r['head'],staff,unit)if f['accepted']and np.hypot(*(np.array(f['center'])-r['head']['center']))<.35*unit]
        if len(fits)!=1:return None
        f=fits[0];t=next(t['ink']for t in head_templates(round(unit,1))if t['font']==f['font']and t['kind']==f['kind']);left=f['center'][0]-t.shape[1]//2;top=f['center'][1]-t.shape[0]//2
        for gy,gx in zip(*np.where(t)):
            yy,xx=top+int(gy)-ya,left+int(gx)-xa
            if 0<=yy<valid.shape[0]and 0<=xx<valid.shape[1]:valid[yy,xx]=0
        ps=r['value']['stem']
        if ps:
            low,high=sorted([ps['head_y'],ps['free_y']]);lo,hi=max(0,round(ps['x']-.13*unit)-xa),min(valid.shape[1],round(ps['x']+.13*unit)+1-xa);aa,bb=max(0,round(low)-ya),min(valid.shape[0],round(high)+1-ya)
            if hi>lo and bb>aa:valid[aa:bb,lo:hi]=0
        peer_proofs.append({'source_role_id':r['id'],'positive_actual_head':f,'actual_source_stem':ps})
    owned_exclusions={'actual_connected_stem':ss,'stem_half_width_spaces':.13,'actual_ledger_strokes':[p for p in hf['actual_line_proofs']['proofs']if p['kind']=='actual_lattice_ledger_stroke'],'independently_competed_head_kind':hf['kind'],'independently_owned_peer_head_and_stem_proofs':peer_proofs,'exact_overprinting_on_owned_head_not_certified':True}
    # Independently trace actual long horizontal ink, including an almost
    # horizontal tie through the sign corridor. The same six-space physical
    # opening is already used by the flag reader. Thick/short components do
    # not qualify; only actual opened pixels in thin row runs are owned.
    lx=max(0,xa-round(6*unit));rx=min(gray.shape[1],xb+round(6*unit));wide=(gray[ya:yb,lx:rx]<140).astype(np.uint8)
    long=cv2.morphologyEx(wide,cv2.MORPH_OPEN,np.ones((1,round(6*unit)),np.uint8))[:,xa-lx:xb-lx]
    active=np.flatnonzero(np.any(long,axis=1));runs=[]
    for yy in active:
        if not runs or yy>runs[-1][-1]+1:runs.append([])
        runs[-1].append(int(yy))
    owned=[]
    for run in runs:
        if run[-1]-run[0]+1>.3*unit:continue
        for yy in run:valid[yy,long[yy]>0]=0
        owned.append({'y_bounds':[ya+run[0],ya+run[-1]],'minimum_actual_horizontal_span_spaces':6,'only_opened_actual_ink_pixels_masked':True})
    owned_exclusions['independently_proved_long_thin_horizontal_strokes']=owned
    owned_symbols=[]
    for sign in owned_signs or []:
        if sign['head_center']==head['center']:continue
        glyph=sign['glyph'];matches=[q for q in actual_signs(gray,sign['head_center'],unit,left_boundary)if q['box']==glyph['box']and q['source_glyph_sha256']==glyph['source_glyph_sha256']and q['classification']['kind']==sign['kind']and q['classification']['distance']<.6 and q['classification']['margin']>.6]
        if len(matches)!=1:return None
        gx,gy,gw,gh=glyph['box'];lo,hi=max(0,gx-xa),min(valid.shape[1],gx+gw-xa);aa,bb=max(0,gy-ya),min(valid.shape[0],gy+gh-ya)
        # Only source ink in an independently classified complete symbol is
        # excluded, with the physical owner recorded. White pixels and all
        # source ink outside that actual symbol remain observations.
        if hi>lo and bb>aa:
            observed=(gray[ya+aa:ya+bb,xa+lo:xa+hi]<140)
            view=valid[aa:bb,lo:hi];view[observed]=0
        owned_symbols.append(sign)
    owned_exclusions['independently_owned_actual_accidental_symbols']=owned_symbols
    owned_exclusions['exact_symbol_overprinting_not_certified']=True
    actual*=valid;ranks={};tested=0
    for row in bank:
        t=row['ink'];h,w=t.shape
        if h>actual.shape[0]or w>actual.shape[1]:continue
        match=cv2.matchTemplate(actual,t,cv2.TM_CCORR);mass=cv2.matchTemplate(valid,t,cv2.TM_CCORR);support=match/np.maximum(1,mass)
        # A complete supported sign requires ink in every visible quadrant.
        # A substantial blank mandatory region disproves that whole glyph,
        # even if an unrelated hairpin supports another region. Never mask
        # unexplained source ink or use a quadrant with little visible mass.
        region_count=0
        for top,bottom in [(0,h//2),(h//2,h)]:
            for left,right in [(0,w//2),(w//2,w)]:
                region=np.zeros_like(t);region[top:bottom,left:right]=t[top:bottom,left:right]
                if region.sum()<.1*t.sum():continue
                rm=cv2.matchTemplate(valid,region,cv2.TM_CCORR);ri=cv2.matchTemplate(actual,region,cv2.TM_CCORR);rs=ri/np.maximum(1,rm)
                rs[rm<max(12,.03*unit*unit,.4*region.sum())]=1
                support=np.minimum(support,rs);region_count+=1
        xlo=max(0,round(hx-2.5*unit-w)-xa);xhi=min(support.shape[1],round(hx-.2*unit-w)-xa+1);ylo=max(0,round(hy+row['top_from_origin']-.4*unit)-ya);yhi=min(support.shape[0],round(hy+row['top_from_origin']+.4*unit)-ya+1)
        if xlo>=xhi or ylo>=yhi:continue
        crop=support[ylo:yhi,xlo:xhi].copy();m=mass[ylo:yhi,xlo:xhi];crop[m<max(12,.06*unit*unit,.1*t.sum())]=1
        # Independent accidental centers cannot coincide with a positively
        # owned peer notehead. Exact glyph overprinting remains uncertified.
        yy,xx=np.indices(crop.shape);cx=xx+xa+xlo+w/2;cy=yy+ya+ylo+h/2
        for peer in peer_proofs:
            f=peer['positive_actual_head'];px,py=f['center'];pw,ph=f['size'];crop[(abs(cx-px)<=pw/2)&(abs(cy-py)<=ph/2)]=-1
        _,best,_,loc=cv2.minMaxLoc(crop);px=loc[0]+xlo;py=loc[1]+ylo;tested+=crop.size
        r={k:v for k,v in row.items()if k!='ink'};r.update(maximum_source_support=float(best),source_box=[xa+px,ya+py,w,h],source_expected_ink_pixels=float(mass[py,px]),source_matched_ink_pixels=float(match[py,px]),mandatory_subregion_count=region_count)
        if row['kind']not in ranks or best>ranks[row['kind']]['maximum_source_support']:ranks[row['kind']]=r
    if set(ranks)!=set(CODES):return None
    worst=max(ranks.values(),key=lambda r:r['maximum_source_support'])
    return {'accepted':worst['maximum_source_support']<.4,'largest_supported_glyph_ink_fraction':worst['maximum_source_support'],'support_is_minimum_of_whole_and_visible_mandatory_quadrants':True,'mandatory_region_minimum_original_fraction':.1,'mandatory_region_minimum_visible_fraction':.4,'classes':list(CODES),'all_competing_classes_at_all_scales':True,'fonts':['Bravura.otf','Leland.otf'],'scale_range':[.8,1.2],'maximum_pitch_baseline_error_spaces':.4,'head_gap_range_spaces':[.2,2.5],'tested_integer_pixel_placements':tested,'source_box':[xa,ya,xb-xa,yb-ya],'per_class_worst':list(ranks.values()),'actual_white_pixels_exclude_complete_supported_glyph':True,'minimum_unmasked_expected_ink_pixels':max(12,.06*unit*unit),'minimum_unmasked_expected_fraction':.1,'complete_head_fit':hf,'head_kind_competed_hollow_and_filled':True,'positively_owned_pixel_exclusions':owned_exclusions,'source_ink_not_erased':True,'expected_new_sign_ink_excludes_independently_fitted_head_footprint':True,'reference_used':False}

