"""Bounded multi-scale head evidence; never replace native symbols or tokens."""
import copy
from collections import defaultdict
from fractions import Fraction
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
_paths=sys.path[:]
try:
    sys.path.insert(0,str(ROOT/'round102'))
    from scale_workflow import trial_size
    sys.path.insert(0,str(ROOT/'round103'))
    from missing_heads import proposals
finally:
    sys.path[:]=_paths


def scale_sizes(native,factor):
    primary=trial_size(native,factor)
    neighbor=max(640,primary-32)
    return [primary,neighbor]if neighbor!=primary else[primary]


def musical_claim(token):
    value=lambda k,default:token.get(k,{}).get('v',default)
    ratio=value('tup','none')
    if ratio=='none':ratio=Fraction(1)
    elif ratio!='other':ratio=Fraction(ratio)
    onset=token.get('onset')
    onset=round(onset*48)if onset is not None else None
    return(value('cls',None),value('pos',None),value('voice',None),value('alter',None),
           value('dots',0),value('grace','none'),ratio,onset,token.get('chord',0)>.5)


def compare_claims(first,other):
    a,b=musical_claim(first),musical_claim(other)
    fixed=[0,1,2,3,4,5,8]
    if any(a[i]!=b[i]for i in fixed):return 'conflict'
    weak=False
    if a[6]!=b[6]:
        if min(first.get('tup',{}).get('p',0),other.get('tup',{}).get('p',0))>=.95:return 'conflict'
        weak=True
    if a[7]!=b[7]:
        if min(first.get('onset_p',0),other.get('onset_p',0))>=.95:return 'conflict'
        weak=True
    return 'review'if weak else'agree'


def fuse(native,native_tokens,views,heads,gray):
    if not 1<=len(views)<=2 or len({v['size']for v in views})!=len(views):
        raise ValueError('Use one or two distinct predetermined scale views')
    if len(views)==2 and views[1]['size']!=max(640,views[0]['size']-32):
        raise ValueError('The secondary view must be the predetermined 32px smaller neighbor')
    if [s['i']for s in native['syms']]!=list(range(len(native['syms']))):
        raise ValueError('Native source identities are not contiguous')
    if len(gray)!=native['height']or len(gray[0])!=native['width']:
        raise ValueError('Source pixel dimensions differ')
    groups=defaultdict(list)
    for order,view in enumerate(views):
        layout=view['layout']
        if any(layout[k]!=native[k]for k in ['width','height']):raise ValueError('Alternate image dimensions differ')
        if not isinstance(view['size'],int)or not 640<=view['size']<=4096 or view['size']%32:
            raise ValueError('Invalid alternate scale size')
        symbols={s['i']:s for s in layout['syms']}
        for proof in proposals(native,layout,view['tokens'],heads,gray):
            groups[proof['geometry_head']].append((order,view,proof,symbols[proof['alternate_id']]))
    layout=copy.deepcopy(native);tokens=copy.deepcopy(native_tokens);added=[];conflicts=[];reviews=[]
    for head,options in sorted(groups.items()):
        claims=[v['tokens'][str(p['alternate_id'])]for _,v,p,_ in options]
        agreement=[compare_claims(claims[0],c)for c in claims[1:]]
        if 'conflict'in agreement:
            conflicts.append(dict(geometry_head=head,source_scales=[v['size']for _,v,_,_ in options],
                                  reason='strong_semantic_claims_disagree'));continue
        if 'review'in agreement:
            reviews.append(dict(geometry_head=head,source_scales=[v['size']for _,v,_,_ in options],
                                reason='head_agrees_but_weak_rhythm_claims_differ',rhythm_verified=False))
        order,view,proof,symbol=min(options,key=lambda v:v[0])
        new=copy.deepcopy(symbol);new.update(i=len(layout['syms']),staff=proof['native_staff'],bar=proof['native_bar'])
        layout['syms'].append(new);tokens[str(new['i'])]=copy.deepcopy(view['tokens'][str(proof['alternate_id'])])
        added.append(dict(**proof,native_id=new['i'],selected_size=view['size'],selected_view=order,
                          supporting_sizes=[v['size']for _,v,_,_ in options]))
    return layout,tokens,dict(added=added,conflicts=conflicts,rhythm_review=reviews,native_symbols_preserved=True,
                              native_tokens_preserved=True,whole_page_winner_selection=False,
                              manual_reference_used=False,whole_score_accuracy_verified=False)
