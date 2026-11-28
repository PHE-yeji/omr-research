"""Read an isolated printed header key, with glyph and diatonic-order proof."""
import numpy as np
from source_legacy_accidental_shapes import candidates
from octave_lines import staff_lines
from repair_octave import written_index
from source_quantized_clock import value

def read(gray,staff,clef,heads,unit):
    if not clef.get('accepted')or clef['octave_change']!=0:return None
    x,y,w,h=clef['box'];left=x+w+.15*unit;ys=staff_lines(staff,left);notes=[]
    for hid,head in enumerate(heads):
        hx,hy=head['center']
        if not left+.5*unit<hx<left+14*unit or not ys[0]-5*unit<hy<ys[-1]+5*unit:continue
        v=value(gray,head,staff,unit)
        if v is not None:notes.append((hx,hid,head,v))
    if not notes:return None
    first=min(notes);right=first[0]-.2*unit;found={}
    for cx in np.arange(left+unit,right+1.6*unit,.75*unit):
        for cy in np.arange(ys[0]-1.5*unit,ys[-1]+1.5*unit,.5*unit):
            for r in candidates(gray,[float(cx),float(cy)],unit,left):
                q=r['classification'];gx,gy,gw,gh=r['box']
                if gx+gw>right or q['distance']>=.6 or q['margin']<=.6:continue
                geo=written_index({'center':[gx+gw/2,r['pitch_y']]},staff,(clef['sign'],clef['line'],0),gray)
                if geo is None or geo[1]>.25:continue
                found[tuple(r['box'])]={**r,'written_index':geo[0],'pitch_residual':geo[1],'step':'CDEFGAB'[geo[0]%7],'octave':geo[0]//7}
    rows=sorted(found.values(),key=lambda r:(r['box'][0],-r['box'][2]*r['box'][3]));unique=[]
    for r in rows:
        gx,gy,gw,gh=r['box']
        if any(abs(gx-q['box'][0])<.2*unit and abs(gy-q['box'][1])<.2*unit for q in unique):continue
        unique.append(r)
    if not unique:return None
    group=[unique[0]];tail=[]
    for r in unique[1:]:
        prev=group[-1]
        if not tail and r['box'][0]-(prev['box'][0]+prev['box'][2])<.8*unit:group.append(r)
        else:tail.append(r)
    kind=group[0]['classification']['kind'];order='FCGDAEB'if kind=='sharp'else'BEADGCF'if kind=='flat'else''
    if not order or not 1<=len(group)<=7 or any(r['classification']['kind']!=kind or r['step']!=order[j]for j,r in enumerate(group)):return None
    if any(b['box'][0]-a['box'][0]<.4*unit or b['box'][0]-a['box'][0]>1.4*unit for a,b in zip(group,group[1:])):return None
    # A separate note accidental is allowed only next to the first source head.
    if any(first[0]-(r['box'][0]+r['box'][2])>1.6*unit for r in tail):return None
    if group[0]['box'][0]-left>2.5*unit:return None
    return {'accepted':True,'fifths':len(group)*(1 if kind=='sharp'else-1),'source_glyphs':group,'following_note_signs':tail,'first_source_head_id':first[1],'first_source_head':first[2],'source_box':[round(left),round(ys[0]-3*unit),round(right-left),round(10*unit)],'source_clef':clef,'shape_class_competition':True,'actual_diatonic_key_order':True,'reference_used':False}
