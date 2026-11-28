from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];source=(ROOT/'rhythm/source_meter_context.py').read_text(encoding='utf-8');source=source.replace('from source_meter_glyphs import detect','from multi_meter_glyphs import detect');needle='def run(pages,out):'
helper='''def match_start_token(token,starts):
    point=token.get('image_coordinates')
    if point is None:return None
    x,y=point
    for g in starts:
        center=(g['upper']['center'][1]+g['lower']['center'][1])/2
        if abs(x-g['x'])<2*g['unit']and abs(y-center)<3*g['unit']:
            return {'basis':'near_actual_start_signature','staff_indices':[g['staff_index']]}
    # A single model token can attend between two printed grand-staff
    # signatures. Both actual numerical words must agree at the same column.
    for a in starts:
        for b in starts:
            if {a['staff_index'],b['staff_index']}!={0,1}or(a['numerator'],a['denominator'])!=(b['numerator'],b['denominator']):continue
            unit=min(a['unit'],b['unit'])
            if abs(a['x']-b['x'])>=.3*unit or abs(x-(a['x']+b['x'])/2)>=2*unit:continue
            ay=(a['upper']['center'][1]+a['lower']['center'][1])/2;by=(b['upper']['center'][1]+b['lower']['center'][1])/2
            if min(ay,by)<=y<=max(ay,by):return {'basis':'two_independent_agreeing_printed_staff_signatures_at_same_column','staff_indices':[0,1],'numerator':a['numerator'],'denominator':a['denominator']}
    return None

'''
assert source.count(needle)==1;source=source.replace(needle,helper+needle).replace('reasons=[];established=False','reasons=[];established=False;token_matches=[]')
old="""            matched=all(t.get('image_coordinates') is not None and any(
                abs(t['image_coordinates'][0]-g['x'])<2*g['unit'] and
                abs(t['image_coordinates'][1]-(g['upper']['center'][1]+g['lower']['center'][1])/2)<3*g['unit']
                for g in starts) for t in meter_tokens)"""
new="""            token_matches=[match_start_token(t,starts)for t in meter_tokens]
            matched=all(v is not None for v in token_matches)"""
assert source.count(old)==1;source=source.replace(old,new).replace("'actual_source_sha256':sha(source),'glyphs':glyphs,","'actual_source_sha256':sha(source),'glyphs':glyphs,'model_time_token_matches':token_matches,")
source=source.replace("r['upper']['classification']['accepted'] or r['lower']['classification']['accepted']]","r['upper']['classification']['accepted'] or r['lower']['classification']['accepted'] or r.get('basis')=='actual_stacked_numeric_words_shape_and_five_line_geometry']")
(ROOT/'round32/multi_meter_context.py').write_text(source,encoding='utf-8')
print('Created source-only multi-digit context prototype with explicit column evidence.')
