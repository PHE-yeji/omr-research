"""Corroborate weak existing fields from both fixed views; never replace native tokens."""
from math import hypot
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
_paths=sys.path[:]
try:
    sys.path.insert(0,str(ROOT/'round103'))
    from missing_heads import center,staff_match
finally:sys.path[:]=_paths

THRESHOLDS={'real':.99,'cls':.99,'pos':.95,'voice':.95}


def corroborate(native,tokens,views):
    if len(views)!=2 or views[1]['size']!=max(640,views[0]['size']-32):return {}
    result={}
    for symbol in native['syms']:
        if symbol['cls']!='note_16th':continue
        token=tokens.get(str(symbol['i']),{})
        weak=[k for k,p in THRESHOLDS.items()if token.get(k,{}).get('p',0)<p]
        if not weak:continue
        si=symbol.get('staff',-1)
        if not 0<=si<len(native['staves']):continue
        staff=native['staves'][si];x,y=center(symbol);support=[]
        for view in views:
            layout=view['layout']
            if any(layout[k]!=native[k]for k in ['width','height']):continue
            staves=[i for i,s in enumerate(layout['staves'])if staff_match(staff,s)]
            if len(staves)!=1:continue
            candidates=[s for s in layout['syms']if s.get('staff')==staves[0]and s['cls'].startswith('note_')
                and hypot(center(s)[0]-x,center(s)[1]-y)<.35*staff['sp']]
            if len(candidates)!=1:continue
            other=candidates[0];q=view['tokens'].get(str(other['i']),{})
            if any(q.get(k,{}).get('p',0)<p for k,p in THRESHOLDS.items()):continue
            if any(q.get(k,{}).get('v')!=token.get(k,{}).get('v')for k in ['cls','pos','voice','dots','grace']):continue
            support.append(dict(size=view['size'],alternate_symbol=other['i'],
                fields={k:q[k]for k in THRESHOLDS},basis='same_source_same_native_claim_in_both_fixed_views'))
        result[symbol['i']]=dict(accepted=len(support)==2,support=support,weak_native_fields=weak,
                                 native_probabilities_unchanged=True,views_are_correlated=True)
    return result
