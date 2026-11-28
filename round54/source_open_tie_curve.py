"""Read a clear open source arc outside a five-line staff, without model labels.

The reader measures a continuous quadratic-like ink ridge with two visible
ends, a single outward bulge, thin taper and bounded fit error. Only the small
columns occupied by an independently measured stem may be hidden. No gap is
filled using a score name, pitch, expected curve or reference image.
"""
import itertools
import cv2,numpy as np
from octave_lines import staff_lines
from source_backbone_values import stem

def read(gray,head,staff,unit,endpoint):
    if endpoint not in ['start','stop']:raise ValueError('Unknown endpoint')
    hx,hy=head['center'];u=unit;ys=staff_lines(staff,hx);staff_end=max(p['source_lines'][0][0]for p in staff['points']);proofs=[]
    stems=[s for up in [True,False]if(s:=stem(gray,head,u,up))is not None]
    if len(stems)!=1:return {'accepted':False,'reason':'unique_actual_stem_required','candidates':[]}
    ss=stems[0]
    for side in [-1,1]:
        low,high=sorted([hy+side*.25*u,hy+side*3*u])
        # No masking of a crossing staff, lyric, ledger or arbitrary component.
        # Unsupported curves among staff lines explicitly abstain.
        if not(high<ys[0]-.3*u or low>ys[-1]+.3*u):continue
        xa=max(0,round(hx+.4*u)if endpoint=='start'else round(hx-4*u));xb=min(gray.shape[1],round(staff_end+.3*u)if endpoint=='start'else round(hx+1.1*u));ya=max(0,round(low));yb=min(gray.shape[0],round(high));ink=(gray[ya:yb,xa:xb]<140).astype('uint8')
        if not ink.size:continue
        slo=max(xa,round(ss['x']-.17*u));shi=min(xb,round(ss['x']+.17*u)+1)
        if shi>slo:ink[:,slo-xa:shi-xa]=0
        _,labels,stats,_=cv2.connectedComponentsWithStats(ink);components=[]
        for label,(x,y,w,h,area)in enumerate(stats[1:],1):
            # Cut-off head/stem/body fragments cannot constitute an arc end.
            if area<.025*u*u or x==0 or y==0 or x+w==ink.shape[1]or y+h==ink.shape[0]:continue
            if w<.3*u or not .08*u<h<2.5*u:continue
            yy,xx=np.where(labels==label);components.append({'label':label,'points':np.column_stack([xx+xa,side*(yy+ya-hy)]),'box':[int(x+xa),int(y+ya),int(w),int(h),int(area)]})
        # At most two real components separated solely by the measured stem.
        for size in [1,2]:
            for cc in itertools.combinations(components,size):
                cc=sorted(cc,key=lambda c:c['box'][0]);points=np.concatenate([c['points']for c in cc]);x0,x1=float(points[:,0].min()),float(points[:,0].max());width=x1-x0
                if size==2:
                    gaplo=cc[0]['box'][0]+cc[0]['box'][2];gaphi=cc[1]['box'][0]
                    if not(shi>slo and slo-1<=gaplo<=shi and slo<=gaphi<=shi+1):continue
                if endpoint=='start':
                    if not .4*u<x0-hx<1.8*u or not 2*u<width<24*u or not -.15*u<staff_end-x1<.7*u:continue
                elif not(-3.5*u<x0-hx<-.55*u and -.8*u<x1-hx<.7*u and .7*u<width<4.1*u):continue
                profile=[];valid=True
                for x in range(round(x0),round(x1)+1):
                    yy=np.sort(points[points[:,0]==x,1])
                    if not len(yy):
                        if not slo<=x<shi:valid=False;break
                        continue
                    if np.max(np.diff(yy),initial=0)>1.1:valid=False;break
                    profile.append([x,float(np.median(yy)),len(yy)])
                if not valid or len(profile)<.65*(width+1):continue
                a=np.array(profile);t=(a[:,0]-x0)/width;poly=np.polyfit(t,a[:,1],2);fit=np.polyval(poly,t);residual=float(np.sqrt(np.mean((fit-a[:,1])**2)));vertex=float(-poly[1]/(2*poly[0]));sag=float(-poly[0]/4);left=float(np.polyval(poly,0));right=float(np.polyval(poly,1));p95=float(np.percentile(a[:,2],95));middle=float(np.median(a[(t>.25)&(t<.75),2]));ends=float(np.median(a[(t<.12)|(t>.88),2]))
                # A broken beginning can leave a shorter apparently smooth
                # arc. Explain all nearby source components at the fitted arc
                # height, including fragments too small to seed a candidate.
                chosen={c['label']for c in cc};ylo=min(c['box'][1]for c in cc);yhi=max(c['box'][1]+c['box'][3]for c in cc);unexplained=[]
                for label,(x,y,w,h,area)in enumerate(stats[1:],1):
                    if label in chosen or area<.025*u*u:continue
                    ax,ay=x+xa,y+ya
                    if x0-u<ax+w and ax<x1+u and ay>=ylo-.12*u and ay+h<=yhi+.12*u:unexplained.append(label)
                if unexplained:continue
                if not(poly[0]<0 and .25<vertex<.75 and .2*u<sag<1.3*u and residual<.1*u and .2*u<left<1.5*u and .2*u<right<1.5*u and abs(left-right)<.55*u and p95<.45*u and ends<=middle):continue
                proofs.append({'accepted':True,'endpoint':endpoint,'side':side,'source_box':[int(x0),int(min(c['box'][1]for c in cc)),int(width+1),int(max(c['box'][1]+c['box'][3]for c in cc)-min(c['box'][1]for c in cc))],'source_component_boxes':[c['box']for c in cc],'visible_column_count':len(profile),'span_columns':round(width+1),'normalized_quadratic':poly.tolist(),'fit_rms_pixels':residual,'bulge_spaces':sag/u,'vertex_fraction':vertex,'head_end_gaps_spaces':[left/u,right/u],'ridge_thickness95_spaces':p95/u,'median_middle_thickness':middle,'median_end_thickness':ends,'actual_stem':ss,'stem_occluded_columns':[slo,shi]if shi>slo else None,'actual_staff_end':staff_end,'unit':u,'head':head,'pixel_profile':profile,'only_measured_stem_columns_may_be_missing':True,'source_corridor_outside_five_lines':True,'reference_used':False})
    return proofs[0]if len(proofs)==1 else {'accepted':False,'reason':'source_open_arc_not_unique_or_unproved','candidates':proofs}
