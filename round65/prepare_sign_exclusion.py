from pathlib import Path

R=Path(__file__).resolve().parents[1];O=R/'round65'
s=(R/'experimental/source_recovered_sign_exclusion.py').read_text()
s=s.replace('import functools','import functools,hashlib\nfrom source_legacy_accidental_shapes import candidates as actual_signs')
s=s.replace('def read(gray,head,staff,unit,left_boundary,owned_rows=None):','def read(gray,head,staff,unit,left_boundary,owned_rows=None,owned_signs=None):')
anchor="    owned_exclusions['independently_proved_long_thin_horizontal_strokes']=owned\n    actual*=valid;ranks={};tested=0"
replacement="""    owned_exclusions['independently_proved_long_thin_horizontal_strokes']=owned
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
    actual*=valid;ranks={};tested=0"""
assert s.count(anchor)==1;s=s.replace(anchor,replacement)
(O/'source_symbol_owned_sign_exclusion.py').write_text(s)
s=(O/'source_symbol_owned_chord_clock_v2.py').read_text().replace('from source_recovered_sign_exclusion import read as exclude_sign','from source_symbol_owned_sign_exclusion import read as exclude_sign')
s=s.replace("u,lb['x'],rows)","u,lb['x'],rows,list(explicit.values()))")
(O/'source_symbol_owned_chord_clock_v3.py').write_text(s)
s=(O/'source_symbol_owned_chord_export_v2.py').read_text().replace('from source_symbol_owned_chord_clock_v2 import plan as replan','from source_symbol_owned_chord_clock_v3 import plan as replan')
(O/'source_symbol_owned_chord_export_v3.py').write_text(s)
s=(O/'development_v2.py').read_text().replace('source_symbol_owned_chord_clock_v2','source_symbol_owned_chord_clock_v3').replace('source_symbol_owned_chord_export_v2','source_symbol_owned_chord_export_v3').replace('-v2','-v3')
(O/'development_v3.py').write_text(s)
print('Prepared current-pixel owned sign exclusion prototype')
