"""Disprove a tiny off-lattice head hypothesis only on an actual thick rail.

This is not a generic small-head deletion rule. A real source lobe surviving
rail/stem removal, a pitch-row location, or absent long-rail proof vetoes it.
"""
import cv2,numpy as np
from beam_graph import physical_line
from repair_octave import written_index
def read(gray,head,staff,clef,u):
    w,h=head['size'];x,y=head['center']
    if max(w,h)>.4*u or min(w,h)>.3*u:return None
    wi=written_index(head,staff,clef,gray)
    if wi is None or wi[1]<.32:return None
    xa,xb=max(0,round(x-5*u)),min(gray.shape[1],round(x+5*u));ya,yb=max(0,round(y-2*u)),min(gray.shape[0],round(y+2*u));ink=(gray<130).astype('uint8')*255
    lines=cv2.HoughLinesP(ink[ya:yb,xa:xb],1,np.pi/1800,threshold=max(10,round(2*u)),minLineLength=round(3*u),maxLineGap=round(.1*u));choices=[]
    if lines is None:return None
    for x1,y1,x2,y2 in lines[:,0]:
        x1+=xa;x2+=xa;y1+=ya;y2+=ya
        if x1>x2:x1,x2,y1,y2=x2,x1,y2,y1
        if x2==x1:continue
        slope=(y2-y1)/(x2-x1);intercept=y1-slope*x1
        if abs(slope)>.4 or abs(slope*x+intercept-y)>.4*u:continue
        rail=physical_line(ink,[x1,y1,x2,y2],u)
        if rail is None or rail['x_end']-rail['x_start']<4*u or rail['sample_support']<.93 or not .25*u<rail['thickness']<.8*u:continue
        if not rail['x_start']<=x<=rail['x_end']or abs(rail['slope']*x+rail['intercept']-y)>.15*u:continue
        # At least one long side must continue from this corner; pure note
        # ovals or detached dots cannot supply this continuous ink proof.
        if max(x-rail['x_start'],rail['x_end']-x)<3*u:continue
        choices.append(rail)
    if not choices:return None
    choices.sort(key=lambda r:abs(r['slope']*x+r['intercept']-y));rail=choices[0]
    # Work in a rail-aligned local patch. Remove only pixels whose long
    # horizontal/vertical support independently proves a rail or narrow stem.
    px1,px2=max(0,round(x-.85*u)),min(gray.shape[1],round(x+.85*u));py1,py2=max(0,round(y-1.2*u)),min(gray.shape[0],round(y+1.2*u));cols=np.arange(px1,px2);rows=np.arange(py1,py2);xx=np.tile(cols,(len(rows),1)).astype('float32');yy=(rows[:,None]+rail['slope']*(cols[None,:]-x)).astype('float32');aligned=(cv2.remap(gray,xx,yy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=255)<140).astype('uint8')*255
    # A wider extraction makes long support independent of the small box.
    wide_cols=np.arange(max(0,round(x-3*u)),min(gray.shape[1],round(x+3*u)));wx=np.tile(wide_cols,(len(rows),1)).astype('float32');wy=(rows[:,None]+rail['slope']*(wide_cols[None,:]-x)).astype('float32');wide=(cv2.remap(gray,wx,wy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=255)<140).astype('uint8')*255
    horizontal=cv2.morphologyEx(wide,cv2.MORPH_OPEN,np.ones((1,round(2.8*u)),np.uint8));crop=horizontal[:,px1-wide_cols[0]:px2-wide_cols[0]];clean=cv2.subtract(aligned,crop);vertical=cv2.morphologyEx(clean,cv2.MORPH_OPEN,np.ones((round(1.2*u),1),np.uint8));clean=cv2.subtract(clean,vertical)
    center_x=x-px1;center_y=y-py1;patch=(clean[max(0,round(center_y-.6*u)):min(clean.shape[0],round(center_y+.6*u)+1),max(0,round(center_x-.6*u)):min(clean.shape[1],round(center_x+.6*u)+1)]>0).astype('uint8');radius=float(cv2.distanceTransform(patch,cv2.DIST_L2,3).max())if patch.size else 99
    if radius>.1*u:return None
    return {'tiny_model_dimensions':list(head['size']),'source_pitch_row_residual':wi[1],'actual_long_thick_rail':rail,'source_center_distance_to_rail':float(abs(rail['slope']*x+rail['intercept']-y)),'remaining_source_lobe_max_radius':radius,'maximum_remaining_radius':.1*u,'source_lobe_box':[px1,py1,px2,py2],'reference_used':False,'reason':'tiny_off_pitch_lattice_fragment_lies_inside_proved_long_rail_without_independent_head_lobe'}
