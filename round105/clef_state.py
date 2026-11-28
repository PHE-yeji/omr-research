"""Separate source-proved opening clefs from later internal clef changes."""
import copy


def cx(symbol):
    return (symbol['box'][0]+symbol['box'][2])/2


def clef_code(symbol,tokens):
    token=tokens.get(str(symbol['i']),{})
    cls=token.get('cls',{}).get('v',symbol['cls'])
    return cls[5:] if cls.startswith('clef_') else None


def proven(symbol,tokens,proofs):
    token=tokens.get(str(symbol['i']),{});proof=proofs.get(str(symbol['i']),{})
    if not proof.get('accepted') or proof.get('clef')!=clef_code(symbol,tokens):return None
    if token.get('real',{}).get('p',0)<.9 or token.get('cls',{}).get('p',0)<.99:return None
    return proof['clef']


def bars(layout,tokens,staff_index):
    for bar_index,measure in enumerate(layout['staves'][staff_index]['bars']):
        symbols=[s for s in layout['syms'] if s['staff']==staff_index and s['bar']==bar_index]
        content=[s for s in symbols if s['cls'].startswith(('note_','rest_','mRest_'))
                 and tokens.get(str(s['i']),{}).get('real',{}).get('p',0)>=.5]
        if not content:yield measure,None,[],[];continue
        first=min(content,key=cx)
        clefs=sorted([s for s in symbols if s['cls'].startswith('clef_')],key=cx)
        prefix=[s for s in clefs if s['box'][2]<first['box'][0]]
        internal=[s for s in clefs if cx(s)>cx(first)]
        yield measure,first,prefix,internal


def candidate_staves(layout,tokens):
    result=[]
    for si in range(len(layout['staves'])):
        expected=None
        for measure,first,prefix,internal in bars(layout,tokens,si):
            old=tokens.get(str(measure),{}).get('clef',{}).get('v')
            if prefix:expected=clef_code(prefix[-1],tokens)
            if first and expected and old is not None and old!=expected:
                if prefix or old in [clef_code(s,tokens)for s in internal]:
                    result.append(si);break
            if internal:expected=clef_code(internal[-1],tokens)
    return result


def revise_context(layout,tokens,proofs,prefix_evidence):
    revised=copy.deepcopy(tokens);changes=[];review=[]
    for si in range(len(layout['staves'])):
        if not any(s['staff']==si and str(s['i'])in proofs for s in layout['syms']):continue
        trusted=None
        for measure,first,prefix,internal in bars(layout,tokens,si):
            token=revised.get(str(measure),{})
            if 'clef'not in token or first is None:trusted=None;continue
            old=token['clef']['v'];start=None;new=old;basis=None
            if prefix:
                values=[proven(s,tokens,proofs)for s in prefix]
                if all(values):
                    start=values[-1];new=start;basis='complete_source_opening_clef'
                else:review.append(dict(measure_symbol=measure,reason='unconfirmed_opening_clef'))
            elif trusted:
                if old is None or old==trusted:start=trusted
                elif old in [clef_code(s,tokens)for s in internal] and prefix_evidence.get(str(measure),{}).get('clear'):
                    start=trusted;new=None;basis='proved_prior_end_and_no_opening_glyph'
                else:review.append(dict(measure_symbol=measure,reason='unproved_declared_start_or_prefix_ink'))
            if new!=old:
                token['clef']['v']=new
                changes.append(dict(measure_symbol=measure,source_staff=si,old_value=old,new_value=new,
                                    effective_start=start,basis=basis,
                                    source_prefix=[s['i']for s in prefix],
                                    internal_clefs_preserved=[s['i']for s in internal]))
            trusted=proven(internal[-1],tokens,proofs)if internal else start
    return revised,dict(changes=changes,review=review,source_ids_and_internal_glyph_tokens_preserved=True)
