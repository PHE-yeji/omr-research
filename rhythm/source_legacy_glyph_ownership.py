"""Own isolated actual accidental glyphs by written pitch, including chords.

Uses strong generic-font shape agreement and actual pitch-baseline geometry.
An uninformative head-window CNN does not veto a fully isolated printed sign.
Each physical glyph may belong to only one independently located source head.
"""
from source_legacy_accidental_shapes import candidates
ALTERS={'flat':-1,'natural':0,'sharp':1,'double_sharp':2,'double_flat':-2}

def read(gray,attacks,unit,left_boundaries):
    evidence=[]
    for a in attacks:
        for h in a['heads']:
            hi=h['head_id'];cc=candidates(gray,h['center'],unit,left_boundaries.get(hi))
            accepted=[c for c in cc if c['classification']['distance']<.6 and c['classification']['margin']>.6
                      and .2<c['head_gap_units']<2.5 and c['pitch_residual_units']<.4]
            if not accepted:continue
            accepted.sort(key=lambda c:c['box'][0]+c['box'][2]);right=accepted[-1];prefix=accepted[:-1]
            if prefix:
                if len(prefix)!=1 or prefix[0]['classification']['kind']!='natural'or right['classification']['kind']=='natural':continue
                gap=right['box'][0]-(prefix[0]['box'][0]+prefix[0]['box'][2])
                if not -.1*unit<=gap<=.6*unit:continue
            kind=right['classification']['kind']
            evidence.append({'head_id':hi,'kind':kind,'alter':ALTERS[kind],'glyph':right,'cancellation_prefix_glyphs':prefix,
                'measure':a['measure'],'staff':h['staff'],'head_center':h['center'],
                'basis':'isolated_actual_glyph_strong_font_shape_and_pitch_baseline','reference_used':False})
    owned=[]
    for e in sorted(evidence,key=lambda e:(e['glyph']['pitch_residual_units'],e['glyph']['head_gap_units'])):
        x,y,w,h=e['glyph']['box'];collision=False
        for o in owned:
            ox,oy,ow,oh=o['glyph']['box'];inter=max(0,min(x+w,ox+ow)-max(x,ox))*max(0,min(y+h,oy+oh)-max(y,oy))
            if inter>.6*min(w*h,ow*oh):collision=True;break
        if not collision:owned.append(e)
    return {e['head_id']:e for e in owned}
