"""Classify whole header components once, without moving crop boundaries."""
import hashlib
import cv2,numpy as np
from source_legacy_accidental_shapes import classify
from source_quantized_clock import value
from source_consensus_ruler_pitch import read as pitch
from octave_lines import staff_lines


def read(gray,staff,clef,heads,unit):
    if not clef.get('accepted')or clef['octave_change']!=0:return None
    x,y,w,h=clef['box'];left=x+w+.15*unit;ys=staff_lines(staff,left);notes=[]
    for hi,head in enumerate(heads):
        hx,hy=head['center']
        if left+.5*unit<hx<left+14*unit and ys[0]-5*unit<hy<ys[-1]+5*unit:
            vv=value(gray,head,staff,unit)
            if vv is not None:notes.append((hx,hi,head))
    if not notes:return None
    first=min(notes);xa,xb=round(left),round(first[0]-.2*unit);ya,yb=max(0,round(ys[0]-3*unit)),min(gray.shape[0],round(ys[-1]+3*unit));ink=(gray[ya:yb,xa:xb]<150).astype('uint8');wide=(gray[ya:yb,max(0,xa-round(4*unit)):min(gray.shape[1],xb+round(4*unit))]<150).astype('uint8');hor=cv2.morphologyEx(wide,cv2.MORPH_OPEN,np.ones((1,round(3*unit)),np.uint8));offset=xa-max(0,xa-round(4*unit));clean=ink*(1-hor[:,offset:offset+ink.shape[1]]);clean=cv2.morphologyEx(clean,cv2.MORPH_CLOSE,np.ones((max(2,round(.25*unit)),max(1,round(.15*unit))),np.uint8));_,labels,stats,_=cv2.connectedComponentsWithStats(clean);found=[]
    for i,(a,b,ww,hh,area)in enumerate(stats[1:],1):
        if not .3*unit<ww<1.9*unit or not .65*unit<hh<3.7*unit or area<.16*unit*unit:continue
        if a==0 or b==0 or a+ww>=ink.shape[1]or b+hh>=ink.shape[0]:return None
        glyph=(labels[b:b+hh,a:a+ww]==i).astype('uint8');cl=classify(glyph)
        if cl['distance']>=.6 or cl['margin']<=.6:continue
        pitch_y=ya+b+hh*cl['pitch_baseline_fraction'];geo=pitch(gray,{'center':[xa+a+ww/2,pitch_y],'size':[unit,unit*.8]},staff,(clef['sign'],clef['line'],0),unit)
        if geo is None:return None
        found.append({'box':[xa+int(a),ya+int(b),int(ww),int(hh)],'pitch_y':float(pitch_y),'step':'CDEFGAB'[geo['index']%7],'octave':geo['index']//7,'classification':cl,'source_glyph_sha256':hashlib.sha256(glyph.tobytes()).hexdigest(),'complete_component_not_window_clipped':True})
    found.sort(key=lambda q:q['box'][0])
    if not found:return None
    group=[found[0]];tail=[]
    for r in found[1:]:
        prev=group[-1];gap=r['box'][0]-(prev['box'][0]+prev['box'][2])
        if not tail and gap<.8*unit:group.append(r)
        else:tail.append(r)
    kind=group[0]['classification']['kind'];order='FCGDAEB'if kind=='sharp'else'BEADGCF'if kind=='flat'else''
    if not order or not 1<=len(group)<=7 or any(r['classification']['kind']!=kind or r['step']!=order[i]for i,r in enumerate(group)):return None
    if any(not .4*unit<b['box'][0]-a['box'][0]<1.4*unit for a,b in zip(group,group[1:]))or group[0]['box'][0]-left>2.5*unit:return None
    if any(first[0]-(q['box'][0]+q['box'][2])>1.6*unit for q in tail):return None
    return {'accepted':True,'fifths':len(group)*(1 if kind=='sharp'else-1),'source_glyphs':group,'following_note_signs':tail,'first_source_head_id':first[1],'first_source_head':first[2],'source_clef':clef,'source_box':[xa,ya,xb-xa,yb-ya],'shape_class_competition':True,'actual_diatonic_key_order':True,'all_sign_components_whole':True,'reference_used':False}
