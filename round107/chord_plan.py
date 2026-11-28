"""Source-only chord-triplet plans bound to exact final note ownership."""
from collections import defaultdict
from fractions import Fraction as F
from pathlib import Path
import sys
import types

from source_chords import prove_group
from timeline import score_rows,validate_group

ROOT=Path(__file__).resolve().parents[1]
_paths=sys.path[:]
try:
    sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT/'round105'),str(ROOT/'round103'),str(ROOT/'round81')]
    from tuplet_digits import detect as digits
    from source_backbone_values import read as written_value
    from clef_evidence import geometry_staff
    from missing_heads import center,ink_support
    from source_faint_stem import stem as long_stem
finally:sys.path[:]=_paths

# Preserve every existing printed-value check; substitute the already tested,
# complete-path reader with an observed end before its 32-space search bound.
long_written_value=types.FunctionType(written_value.__code__,{**written_value.__globals__,'stem':long_stem},
                                     written_value.__name__,written_value.__defaults__)


def bind_owners(root,owners):
    rows=score_rows(root);owned=defaultdict(list);ordinal=0
    for(pi,mi),row in rows.items():
        for index,note in enumerate(row['notes']):
            if ordinal>=len(owners):raise ValueError('Source ownership is shorter than actual notes')
            owner=owners[ordinal];ordinal+=1
            if(owner['part'],owner['measure'])!=(pi,mi):raise ValueError('Source ownership sequence differs')
            proof=owner.get('source_proof')
            if proof:owned[(proof['symbol_index'],proof['source_staff'])].append(dict(
                part=pi,measure=mi,index=index,proof=proof,**note))
    if ordinal!=len(owners):raise ValueError('Source ownership is longer than actual notes')
    return rows,owned


def prefix_anchor(gray,layout,tokens,geometry,proof,owned,first):
    si=proof['source_staff'];bar=proof['source_bar'];voice=proof['source_voice'];unit=layout['staves'][si]['sp']
    first_id=first['proof']['symbol_index'];first_symbol=layout['syms'][first_id];token=tokens[str(first_id)]
    start=F(first['onset'])
    if token.get('onset_p',0)<.98 or token.get('onset')is None or abs(float(start)-token['onset'])>1/96:return None
    previous=[s for s in layout['syms']if s.get('staff')==si and s.get('bar')==bar and s['cls'].startswith('note_')
        and center(s)[0]<center(first_symbol)[0]-.6*unit and tokens.get(str(s['i']),{}).get('voice',{}).get('v')==voice
        and len(owned[(s['i'],si)])==1 and not owned[(s['i'],si)][0]['chord']
        and all(owned[(s['i'],si)][0][k]==first[k]for k in ['part','measure','voice','staff'])]
    if not previous:return None
    previous=max(previous,key=lambda s:center(s)[0]);q=tokens[str(previous['i'])]
    if q.get('onset_p',0)<.98:return None
    found=owned[(previous['i'],si)]
    if len(found)!=1:return None
    prior=found[0]
    if(prior['part'],prior['measure'],prior['voice'],prior['staff'])!=(first['part'],first['measure'],first['voice'],first['staff']):return None
    typ=prior['node'].findtext('type');dots=len(prior['node'].findall('dot'))
    written={'quarter':F(1),'eighth':F(1,2),'16th':F(1,4),'32nd':F(1,8)}
    if typ not in written or dots>2 or q['cls']['v']!='note_'+typ or q.get('dots',{}).get('v',0)!=dots:return None
    if prior['node'].find('time-modification')is not None:return None
    duration=written[typ]*(2-F(1,2**dots))
    if F(prior['onset'])+F(prior['duration'])!=start or F(prior['duration'])!=duration:return None
    if q.get('onset')is None or abs(float(F(prior['onset']))-q['onset'])>1/96:return None
    b=previous['box'];head=dict(center=list(center(previous)),size=[b[2]-b[0],b[3]-b[1]])
    support=[h for h in geometry['heads']if abs(h['center'][0]-head['center'][0])<.35*unit
        and abs(h['center'][1]-head['center'][1])<=h['size'][1]/2+.25*unit]
    staff=geometry_staff(layout['staves'][si],head['center'][0],geometry)
    if len(support)!=1 or staff is None or ink_support(gray,b)<.8:return None
    values=[]
    for up in [True,False]:
        p=written_value(gray,head,staff[1],unit,up,typ,dots)
        if p is None:p=long_written_value(gray,head,staff[1],unit,up,typ,dots)
        if p is not None:values.append(p)
    if len(values)!=1:return None
    return dict(start=str(start),previous_source_symbol=previous['i'],previous_written_value=values[0],
                first_existing_start_preserved=True,absolute_page_clock_independently_certified=False)


def plan(gray,layout,tokens,geometry,root,owners,subgroups,corroboration=None):
    rows,owned=bind_owners(root,owners);proposed=[];review=[]
    dg={d['beam_id']:d for d in digits(gray,dict(beams=subgroups['groups'],unit=subgroups['unit']))}
    for group in subgroups['groups']:
        d=dg.get(group['id'])
        if not d or not d['classification'].get('accepted')or d['classification'].get('value')!=3:continue
        proof=prove_group(gray,layout,tokens,geometry,group,corroboration)
        if not proof['accepted']:continue
        attacks=[];bound_symbols=[];locations=set();notes=[];bad=False
        for symbols in proof['symbol_groups']:
            attack=[]
            for symbol in symbols:
                found=owned[(symbol,proof['source_staff'])]
                if len(found)!=1:bad=True;break
                row=found[0];box=layout['syms'][symbol]['box']
                if any(abs(a-b)>.01 for a,b in zip(row['proof']['source_box'],box)):bad=True;break
                attack.append(row);locations.add((row['part'],row['measure'],row['voice'],row['staff']));notes.append(row)
            if bad:break
            attack.sort(key=lambda r:r['index']);attacks.append([r['index']for r in attack])
            bound_symbols.append([r['proof']['symbol_index']for r in attack])
        if bad or len(locations)!=1:continue
        pi,mi,voice,staff=next(iter(locations));first=min(notes,key=lambda r:r['index'])
        try:validate_group(rows[(pi,mi)],dict(attacks=attacks,written_duration='1/4'))
        except ValueError:
            review.append(dict(source_symbols=bound_symbols,reason='final_chord_ownership_or_nested_notation_unconfirmed'));continue
        # Every same-voice source event inside the printed subgroup must be owned.
        si=proof['source_staff'];unit=layout['staves'][si]['sp'];left=center(layout['syms'][bound_symbols[0][0]])[0]
        right=center(layout['syms'][bound_symbols[-1][0]])[0]
        expected=set(i for a in proof['symbol_groups']for i in a)
        in_span={s['i']for s in layout['syms']if s.get('staff')==si and s.get('bar')==proof['source_bar']
            and s['cls'].startswith(('note_','rest_'))and left-.3*unit<=center(s)[0]<=right+.3*unit
            and tokens.get(str(s['i']),{}).get('real',{}).get('p',0)>=.5
            and tokens.get(str(s['i']),{}).get('voice',{}).get('v')==proof['source_voice']}
        if in_span!=expected:continue
        wanted=[(str(F(first['onset'])+ai*F(1,6)),'1/6')for ai,aa in enumerate(attacks)for _ in aa]
        actual=[(n['onset'],n['duration'])for a in attacks for n in [rows[(pi,mi)]['notes'][i]for i in a]]
        if actual==wanted:continue
        anchor=prefix_anchor(gray,layout,tokens,geometry,proof,owned,first)
        if anchor is None:
            review.append(dict(source_symbols=proof['symbol_groups'],reason='source_prefix_or_start_anchor_unconfirmed'));continue
        proposed.append(dict(part=pi,measure=mi,start=anchor['start'],written_duration='1/4',attacks=attacks,
            source_symbols=bound_symbols,source_staff=si,source_digit=d,source_chords=proof,prefix_anchor=anchor,
            reference_used=False,model_probabilities_modified=False))
    # Identical Hough rails are evidence duplicates; incompatible overlapping groups are refused.
    unique={}
    for p in proposed:unique.setdefault(tuple(i for a in p['source_symbols']for i in sorted(a)),p)
    proposals=list(unique.values());conflicted=set()
    for i,a in enumerate(proposals):
        a_ids={x for g in a['source_symbols']for x in g}
        for j,b in enumerate(proposals[:i]):
            if a['source_staff']==b['source_staff']and a_ids&{x for g in b['source_symbols']for x in g}:conflicted.update([i,j])
    if conflicted:review.extend(dict(source_symbols=proposals[i]['source_symbols'],reason='conflicting_source_groups')for i in sorted(conflicted))
    return dict(proposals=[p for i,p in enumerate(proposals)if i not in conflicted],review=review,
                reference_used=False,whole_score_accuracy_verified=False)
