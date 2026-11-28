"""Plan complete measured tuplet voices from printed digits and companion ink.

The printed actual count, physical attacks, companion normal-count groups and
meter must agree. Ambiguous digits, partial measures, mixed written values or
unsupported accompaniment are left for review rather than forced to a ratio.
"""
import collections
from fractions import Fraction
from tuplet_digits import detect as detect_single_digits
from tuplet_numbers import detect as detect_numbers

def detect_digits(image,beams):
    single=detect_single_digits(image,beams);multiple=detect_numbers(image,beams)
    # A complete adjacent numeral supersedes an isolated fragment of it.
    combined=[]
    for s in single:
        x,y,w,h=s['box']
        contained=any(n['beam_id']==s['beam_id']and n['box'][0]<=x and n['box'][1]<=y and x+w<=n['box'][0]+n['box'][2]and y+h<=n['box'][1]+n['box'][3]for n in multiple)
        if not contained:combined.append(s)
    return combined+multiple


def plan(image,beams,notes,byhead,stats,events,decoded_attacks=None):
    digits=detect_digits(image,beams);index={b['id']:b for b in beams['beams']};groups=[];review=[]
    for digit in digits:
        value=digit['classification']['value'];b=index[digit['beam_id']]
        if value is None:continue
        if value!=b['attack_count']:
            review.append({'beam_id':b['id'],'reason':'printed_digit_not_equal_to_whole_physical_beam_attack_count',
                           'printed_digit':value,'physical_attacks':b['attack_count']});continue
        ids={hi for a in b['attacks']for hi in a['head_ids']};near=[byhead[h]for h in ids if h in byhead]
        if len(near)<2:continue
        locations=collections.Counter((n['measure'],n['staff'],a['staff_index'],n['voice'])for n,a in near)
        loc,count=locations.most_common(1)[0]
        if count<.9*len(near):continue
        mi,staff,si,voice=loc;levels={a['physical_beam_count']for a in b['attacks']}
        if len(levels)!=1 or next(iter(levels))not in[1,2,3,4]:continue
        level=next(iter(levels));groups.append({'beam_id':b['id'],'measure':mi,'staff':staff,'staff_index':si,
                   'voice':voice,'actual_notes':value,'physical_beam_count':level,'head_ids':sorted(ids),
                   'x_start':b['x_start'],'x_end':b['x_end'],'digit_evidence':digit})
    proposals=[]
    buckets=collections.defaultdict(list)
    for g in groups:buckets[(g['measure'],g['staff'],g['staff_index'],g['voice'])].append(g)
    for (mi,staff,si,voice),gg in buckets.items():
        gg.sort(key=lambda g:g['x_start'])
        if len(gg)<2 and not(len(gg)==1 and len(gg[0]['digit_evidence']['classification'].get('components',[]))>=2):continue
        if len({(g['actual_notes'],g['physical_beam_count'])for g in gg})!=1:continue
        head_ids={h for g in gg for h in g['head_ids']}
        nn=[n for n in notes if n['measure']==mi and n['staff']==staff]
        matched_tokens={n['token']['token_index']for h,(n,a)in byhead.items()if h in head_ids}
        if not nn or any(n['token']['token_index']not in matched_tokens for n in nn):continue
        target_events=[e for e in events if e['measure_index']==mi and e['staff']==staff]
        if any(e['rest']or e['grace']for e in target_events):continue
        times=[t for t in stats['time_changes']if t['measure_index']<=mi and t['beats']and t['beat_type']]
        if not times:continue
        meter=Fraction(int(times[-1]['beats'])*4,int(times[-1]['beat_type']))
        level=gg[0]['physical_beam_count'];written=Fraction(1,2**level)
        normal=meter/(written*len(gg))
        if normal.denominator!=1 or not 2<=normal<=16:continue
        normal=int(normal);actual=gg[0]['actual_notes']
        if actual==normal:continue
        other='2'if staff=='1'else'1'
        companion=[e for e in events if e['measure_index']==mi and e['staff']==other and not e['chord']]
        if not companion or any(e['grace']or e['rest']or Fraction(e['duration'])!=written for e in companion):continue
        if [Fraction(e['onset'])for e in companion]!=[written*i for i in range(len(companion))]:continue
        if len(companion)!=normal*len(gg):continue
        # Independently counted companion beams must line up with each tuplet
        # group's physical source span, not just a generated XML bar duration.
        supports=[]
        for g in gg:
            candidates=[]
            for b in beams['beams']:
                if b['id']in {v['beam_id']for v in gg}or b['attack_count']!=normal:continue
                if any(a['physical_beam_count']!=level for a in b['attacks']):continue
                overlap=max(0,min(g['x_end'],b['x_end'])-max(g['x_start'],b['x_start']))
                if overlap<.85*(g['x_end']-g['x_start']):continue
                ids={h for a in b['attacks']for h in a['head_ids']};near=[byhead[h]for h in ids if h in byhead]
                if len(near)<.7*len(ids):continue
                if any(n['measure']!=mi or n['staff']!=other or a['staff_index']//2!=si//2 for n,a in near):continue
                candidates.append(b['id'])
            if len(candidates)==1:
                supports.append(candidates[0]);continue
            # A long explicitly numbered group may span several complete
            # ordinary companion beams. Their source heads must be disjoint,
            # belong to this measure and hand, and cover the entire normal
            # count at the same physically measured written value.
            if len(gg)!=1 or len(g['digit_evidence']['classification'].get('components',[]))<2:break
            pieces=[]
            for cb in beams['beams']:
                if cb['id']in {v['beam_id']for v in gg}or any(a['physical_beam_count']!=level for a in cb['attacks']):continue
                if cb['x_start']<g['x_start']-beams['unit']or cb['x_end']>g['x_end']+beams['unit']:continue
                ids={h for a in cb['attacks']for h in a['head_ids']}
                if len(ids)!=cb['attack_count']or not ids or any(h not in byhead for h in ids):continue
                near=[byhead[h]for h in ids]
                if any(n['measure']!=mi or n['staff']!=other or a['staff_index']//2!=si//2 for n,a in near):continue
                if any(Fraction(n['duration'])!=written for n,a in near):continue
                pieces.append(cb)
            pieces.sort(key=lambda b:b['x_start'])
            if not pieces or sum(b['attack_count']for b in pieces)!=normal:break
            allids=[h for cb in pieces for a in cb['attacks']for h in a['head_ids']]
            if len(set(allids))!=len(allids):break
            if any(b['x_start']<a['x_end']-.5*beams['unit']for a,b in zip(pieces,pieces[1:])):break
            coverage=sum(max(0,min(g['x_end'],cb['x_end'])-max(g['x_start'],cb['x_start']))for cb in pieces)/(g['x_end']-g['x_start'])
            if coverage<.85:break
            supports.append(tuple(cb['id']for cb in pieces))
        if len(supports)!=len(gg)or len(set(supports))!=len(supports):continue
        proposals.append({'measure':mi,'staff':staff,'staff_index':si,'voice':voice,'groups':gg,
              'beam_ids':[g['beam_id']for g in gg],'actual_notes':actual,'normal_notes':normal,
              'written_quarter_value':str(written),'quarter_duration':str(written*Fraction(normal,actual)),
              'meter_quarters':str(meter),'companion_staff':other,'companion_source_beam_ids':supports,
              'companion_attack_count_per_group':normal,'source_digit_read_independently':True,
              'normal_count_supported_by_companion_physical_attacks':True,'reference_used':False,
              'complete_voice_reconstruction':True,'automatic_publication_approved':False})
    # A single source-ordered passage can move between hands/staves while
    # occupying only a portion of each staff's measure. It is not a complete
    # staff voice, but complete physical coverage of the measure plus a printed
    # digit on every beam group can establish a shared measured timeline.
    bymeasure=collections.defaultdict(list)
    for g in groups:bymeasure[g['measure']].append(g)
    decoded={h['head_id']:(a,h)for a in(decoded_attacks or[])for h in a['heads']}
    for mi,gg in bymeasure.items():
        if any(p['measure']==mi for p in proposals):continue
        if len(gg)<3 or len({g['staff']for g in gg})<2:continue
        gg.sort(key=lambda g:g['x_start'])
        if len({(g['actual_notes'],g['physical_beam_count'],g['staff_index']//2)for g in gg})!=1:continue
        if any(b['x_start']<a['x_end']-.5*beams['unit']for a,b in zip(gg,gg[1:])):continue
        ids=[h for g in gg for h in g['head_ids']]
        if len(set(ids))!=len(ids)or any(h not in decoded for h in ids):continue
        ordered=sorted([decoded[h]for h in ids],key=lambda pair:pair[0]['x'])
        if any(len(a['heads'])!=1 for a,h in ordered):continue
        source_notes=[n for n in notes if n['measure']==mi]
        measure_events=[e for e in events if e['measure_index']==mi]
        if len(source_notes)!=len(ids)or any(e['rest']or e['grace']or e['chord']for e in measure_events):continue
        source_notes.sort(key=lambda n:Fraction(n['onset']))
        if any((n['staff'],n['step'],n['octave'])!=(h['staff'],h['step'],h['octave'])for n,(a,h)in zip(source_notes,ordered)):continue
        # Do not use the decoder's cumulative time to infer a ratio. Require
        # each visible written value matches the physical beam level, then
        # solve the independent printed meter against the complete group set.
        level=gg[0]['physical_beam_count'];written=Fraction(1,2**level)
        if any(Fraction(n['duration'])!=written for n in source_notes):continue
        times=[t for t in stats['time_changes']if t['measure_index']<=mi and t['beats']and t['beat_type']]
        if not times:continue
        meter=Fraction(int(times[-1]['beats'])*4,int(times[-1]['beat_type']))
        normal=meter/(written*len(gg));actual=gg[0]['actual_notes']
        if normal.denominator!=1 or not 2<=normal<=16 or normal==actual:continue
        normal=int(normal)
        proposals.append({'measure':mi,'staff':'cross_staff','staff_index':gg[0]['staff_index'],
           'voice':'1','mode':'sequential_staff_handoff','groups':gg,'beam_ids':[g['beam_id']for g in gg],
           'actual_notes':actual,'normal_notes':normal,'written_quarter_value':str(written),
           'quarter_duration':str(written*Fraction(normal,actual)),'meter_quarters':str(meter),
           'source_digit_read_independently':True,'all_source_measure_notes_covered':True,
           'source_order_pitch_and_staff_identity_agree':True,'normal_count_supported_by_complete_source_groups_and_meter':True,
           'reference_used':False,'complete_voice_reconstruction':False,'automatic_publication_approved':False})
    return {'proposals':proposals,'printed_digit_candidates':digits,'review':review,
            'reference_used_for_inference':False}
