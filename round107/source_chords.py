"""Bind existing chord heads to independent regions and complete source stems/rails."""
from pathlib import Path
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
_paths=sys.path[:]
try:
    sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT/'round103'),str(ROOT/'round81')]
    from sloped_stacks import refine
    from missing_heads import ink_support,center
    from source_faint_stem import stem as read_stem
finally:sys.path[:]=_paths


def rail_support(gray,rail,left,right,unit):
    support=[]
    for x in range(round(left),round(right)+1):
        y=round(rail['slope']*x+rail['intercept']);radius=max(1,round(.15*unit))
        a,b=max(0,y-radius),min(gray.shape[0],y+radius+1)
        support.append(bool(0<=x<gray.shape[1]and a<b and np.any(gray[a:b,x]<140)))
    longest=run=0
    for yes in support:
        run=0 if yes else run+1;longest=max(longest,run)
    fraction=sum(support)/len(support)if support else 0.
    return dict(accepted=fraction>=.985 and longest<=max(1,round(.1*unit)),fraction=fraction,longest_gap=longest)


def prove_group(gray,layout,tokens,geometry,group,corroboration=None):
    def refuse(reason):return dict(accepted=False,reason=reason)
    aa=group['attacks']
    if len(aa)!=3 or group.get('physical_beam_count')!=2:return refuse('not_three_double_beam_attacks')
    if len(gray)!=layout['height']or len(gray[0])!=layout['width']:return refuse('source_dimensions_differ')
    owned=[];locations=set();regions=set();bodies=[]
    for attack in aa:
        sx=attack['stem_x'];ids=attack['head_ids']
        if not ids or len(ids)!=len(set(ids)):return refuse('ambiguous_independent_regions')
        if any(i<0 or i>=len(geometry['heads'])for i in ids):return refuse('unknown_independent_region')
        directions={h['stem_direction']for h in attack['heads']}
        if len(directions)!=1:return refuse('inconsistent_stem_directions')
        up=next(iter(directions))=='up';matches=[];coverage=set()
        for symbol in layout['syms']:
            if not symbol['cls'].startswith('note_')or not 0<=symbol.get('staff',-1)<len(layout['staves']):continue
            x,y=center(symbol);staff=layout['staves'][symbol['staff']];unit=staff['sp']
            support=[i for i in ids if abs(x-geometry['heads'][i]['center'][0])<=geometry['heads'][i]['size'][0]/2+.15*unit
                and abs(y-geometry['heads'][i]['center'][1])<=geometry['heads'][i]['size'][1]/2+.25*unit]
            if not support:continue
            if len(support)!=1:return refuse('native_head_has_multiple_region_owners')
            token=tokens.get(str(symbol['i']),{})
            weak=any(token.get(k,{}).get('p',0)<p for k,p in [('real',.99),('cls',.99),('pos',.95)])
            corroborated=(corroboration or {}).get(symbol['i'],{})
            if weak and not corroborated.get('accepted'):return refuse('weak_existing_head_reading')
            if token['cls']['v']!='note_16th'or token.get('grace',{}).get('v')!='none'or token.get('dots',{}).get('v',0)!=0:
                return refuse('not_uniform_ordinary_sixteenths')
            position=((staff['y0']+staff['y1'])/2-y)*2/unit
            if abs(position-token['pos']['v'])>.6:return refuse('source_pitch_position_disagrees')
            edge=symbol['box'][2]if up else symbol['box'][0]
            if abs(edge-sx)>.4*unit:return refuse('head_does_not_touch_the_same_stem')
            if ink_support(gray,symbol['box'])<.8:return refuse('head_ink_missing')
            by=group['slope']*sx+group['intercept']
            if(up and by>=y-2.4*unit)or(not up and by<=y+2.4*unit):return refuse('stem_outer_extension_missing')
            yy=np.arange(round(min(y,by)),round(max(y,by))+1);xx=round(sx)
            if xx<1 or xx>=gray.shape[1]-1 or yy[0]<0 or yy[-1]>=gray.shape[0]:return refuse('stem_outside_source')
            values=np.min(gray[yy,xx-1:xx+2],axis=1);light=float(np.mean(values<140));dark=float(np.mean(values<120))
            if light<.985 or dark<.94:return refuse('complete_shared_stem_not_proved')
            head=dict(center=[x,y],size=[symbol['box'][2]-symbol['box'][0],symbol['box'][3]-symbol['box'][1]])
            if read_stem(gray,head,unit,not up)is not None:return refuse('opposite_source_stem_makes_local_voice_ambiguous')
            coverage.update(support);regions.update(support);locations.add((symbol['staff'],symbol['bar'],token['voice']['v']))
            matches.append(symbol['i']);bodies.append(dict(symbol=symbol['i'],geometry_region=support[0],
                inner_ink_fraction=ink_support(gray,symbol['box']),stem140_support=light,stem120_support=dark,
                fixed_views_for_weak_native_fields=corroborated if weak else None))
        if coverage!=set(ids):return refuse('an_independent_source_region_is_unowned')
        for j,i in enumerate(matches):
            a=center(layout['syms'][i]);u=layout['staves'][layout['syms'][i]['staff']]['sp']
            if any(np.hypot(a[0]-center(layout['syms'][k])[0],a[1]-center(layout['syms'][k])[1])<.4*u for k in matches[:j]):
                return refuse('several_native_ids_share_one_physical_body')
        if len(set(matches))!=len(matches):return refuse('duplicated_existing_head')
        owned.append(sorted(matches))
    if len(locations)!=1:return refuse('different_staff_bar_or_voice')
    if max(map(len,owned))<2:return refuse('no_chord_in_group')
    flat=[i for a in owned for i in a]
    if len(flat)!=len(set(flat)):return refuse('one_head_used_by_several_attacks')
    staff,bar,voice=next(iter(locations));unit=layout['staves'][staff]['sp']
    proof=refine(gray,group,unit)
    if proof is None or proof['count']!=2:return refuse('complete_parallel_rails_not_proved')
    rails=[rail_support(gray,r,aa[0]['stem_x'],aa[-1]['stem_x'],unit)for r in proof['actual_rails']]
    if any(not r['accepted']for r in rails):return refuse('continuous_source_rail_is_broken')
    return dict(accepted=True,symbol_groups=owned,source_staff=staff,source_bar=bar,source_voice=voice,
        geometry_region_count=len(regions),native_head_count=len(flat),bodies=bodies,rails=rails,
        complete_rail_proof=proof,voice_label_preserved_under_unique_physical_stems=True,
        native_voice_probability_not_used_to_assign_a_new_voice=True,native_symbols_added=False,reference_used=False)
