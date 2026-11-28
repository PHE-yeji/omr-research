"""Infer a whole-measure tuplet and ordinary companion from actual ink.

This handles a printed multi-digit group whose model-derived clock may be
wrong. It rebuilds both complete source streams; model onsets are not used
to infer the ratio. A source-rest/grace, partial coverage or missing ink
prevents the proposal rather than being stretched to fit a meter.
"""
import collections
from fractions import Fraction
import cv2,numpy as np
from beam_graph import physical_line
from beam_groups import stroke_stack
from source_clock import head_ink

def beam_evidence(gray,b,decoded,unit):
    ids=[h for a in b['attacks']for h in a['head_ids']]
    if len(ids)!=b['attack_count']or len(set(ids))!=len(ids)or any(i not in decoded for i in ids):return None
    levels={a['physical_beam_count']for a in b['attacks']}
    if len(levels)!=1:return None
    level=next(iter(levels));ink=(gray<110).astype(np.uint8)*255
    x1,x2=min(a['stem_x']for a in b['attacks']),max(a['stem_x']for a in b['attacks'])
    rail=physical_line(ink,[x1,b['slope']*x1+b['intercept'],x2,b['slope']*x2+b['intercept']],unit)
    if rail is None:return None
    proofs=[]
    for a in b['attacks']:
        if len(a['heads'])!=1:return None
        h=a['heads'][0];head=decoded[h['head_id']][1]
        if head['geometry_residual']>.35:return None
        proof=head_ink(gray,{'head':{'center':head['center']}},unit)
        if not proof['accepted']:return None
        x=a['stem_x'];y=b['slope']*x+b['intercept'];stack=stroke_stack(gray,x,y,y,unit)
        if stack['count']!=level:return None
        # Re-read the stem between head and beam, excluding its endpoint ink.
        ya,yb=sorted([head['center'][1],y]);ya=round(ya+.4*unit);yb=round(yb-.4*unit)
        xa=max(0,round(x-.18*unit));xb=min(gray.shape[1],round(x+.18*unit)+1)
        path=np.any(gray[max(0,ya):min(gray.shape[0],yb),xa:xb]<200,axis=1)
        if len(path)<unit or float(np.mean(path))<.85:return None
        proofs.append({'head_id':h['head_id'],'actual_head':proof,'actual_beam_count':stack['count'],'actual_stem_support':float(np.mean(path))})
    return {'beam_id':b['id'],'head_ids':ids,'level':level,'rail':rail,'heads':proofs}

def plan(image,beams,notes,byhead,stats,events,decoded_attacks,digits):
    gray=cv2.imread(str(image),0)if not isinstance(image,np.ndarray)else image
    unit=beams['unit'];decoded={h['head_id']:(a,h)for a in decoded_attacks for h in a['heads']};index={b['id']:b for b in beams['beams']};proposals=[];review=[]
    def refuse(bid,reason):review.append({'beam_id':bid,'reason':reason})
    for digit in digits:
        if len(digit['classification'].get('components',[]))<2:continue
        b=index[digit['beam_id']];actual=digit['classification']['value']
        if actual!=b['attack_count']:refuse(b['id'],'printed_number_differs_from_actual_attacks');continue
        proof=beam_evidence(gray,b,decoded,unit)
        if proof is None:refuse(b['id'],'numbered_group_missing_actual_head_stem_or_beam');continue
        aa=[decoded[h][0]for h in proof['head_ids']];locations={(a['measure'],a['staff'],a['staff_index'],a['logical_voice'])for a in aa}
        if len(locations)!=1:continue
        mi,staff,si,voice=next(iter(locations));other='2'if staff=='1'else'1'
        if any(e['rest']or e['grace']or e['chord']for e in events if e['measure_index']==mi):refuse(b['id'],'measure_has_rest_grace_or_polyphonic_chord');continue
        all_attacks=[a for a in decoded_attacks if a['measure']==mi]
        if any(a['staff']==staff and a['beam_id']!=b['id']for a in all_attacks):refuse(b['id'],'numbered_group_is_not_whole_source_hand');continue
        companion=[a for a in all_attacks if a['staff']==other]
        if not companion or any(len(a['heads'])!=1 or a['system_index']!=si//2 or a['physical_beam_count']!=proof['level']for a in companion):continue
        bids=sorted({a['beam_id']for a in companion},key=lambda bid:index[bid]['x_start']);supports=[beam_evidence(gray,index[bid],decoded,unit)for bid in bids]
        if any(p is None for p in supports):refuse(b['id'],'companion_missing_actual_head_stem_or_beam');continue
        ids=[h for p in supports for h in p['head_ids']]
        if len(set(ids))!=len(ids)or set(ids)!={h['head_id']for a in companion for h in a['heads']}:continue
        if any(index[right]['x_start']<index[left]['x_end']-.5*unit for left,right in zip(bids,bids[1:])):continue
        # Locate all original note identities in one of the two complete
        # source streams. Missing model pitches are allowed; missing source
        # evidence is not. A model-only prefix cannot silently disappear.
        complete=True;coverage=[]
        for hand,source_ids in [(staff,proof['head_ids']),(other,ids)]:
            nn=[n for n in notes if n['measure']==mi and n['staff']==hand]
            matched={n['token']['token_index']:hi for hi,(n,a)in byhead.items()if hi in source_ids and n['measure']==mi and n['staff']==hand}
            if not nn or len(matched)<.8*len(nn)or len(nn)>len(source_ids):complete=False;break
            remaining=set(source_ids)-set(matched.values());unbound=[]
            for n in nn:
                if n['token']['token_index']in matched:continue
                point=n['token']['image_coordinates']
                if point is None:complete=False;break
                options=[hi for hi in remaining if abs(decoded[hi][1]['center'][0]-point[0])<2*unit and abs(decoded[hi][1]['center'][1]-point[1])<6*unit]
                if len(options)!=1:complete=False;break
                hi=options[0];remaining.remove(hi);unbound.append({'token_index':n['token']['token_index'],'source_head_id':hi,'basis':'unique_remaining_source_head_in_attention_window_not_model_pitch'})
            coverage.append({'staff':hand,'model_notes':len(nn),'source_heads':len(source_ids),'bound_model_notes':len(matched),'unique_geometry_context':unbound})
            if not complete:break
        if not complete:refuse(b['id'],'incomplete_source_coverage_of_model_note_identities');continue
        times=[t for t in stats['time_changes']if t['measure_index']<=mi and t['beats']and t['beat_type']]
        if not times:continue
        meter=Fraction(int(times[-1]['beats'])*4,int(times[-1]['beat_type']));written=Fraction(1,2**proof['level']);normal=len(ids)
        if normal*written!=meter or normal==actual:refuse(b['id'],'actual_companion_written_values_do_not_cover_meter');continue
        group={'beam_id':b['id'],'measure':mi,'staff':staff,'staff_index':si,'voice':voice,'actual_notes':actual,'physical_beam_count':proof['level'],'head_ids':proof['head_ids'],'x_start':b['x_start'],'x_end':b['x_end'],'digit_evidence':digit}
        proposals.append({'measure':mi,'staff':staff,'staff_index':si,'voice':voice,'groups':[group],'beam_ids':[b['id']],
            'mode':'parallel_source_companion','source_companion_beam_ids':bids,'reconstruction_beam_ids':[b['id']]+bids,
            'actual_notes':actual,'normal_notes':normal,'written_quarter_value':str(written),'quarter_duration':str(meter/actual),'meter_quarters':str(meter),
            'companion_staff':other,'companion_attack_count':normal,'companion_source_beam_ids':bids,'source_digit_read_independently':True,
            'normal_count_supported_by_companion_physical_attacks':True,'companion_attack_count_per_group':normal,
            'actual_numbered_beam_evidence':proof,'actual_companion_evidence':supports,'model_identity_coverage':coverage,
            'reconstruct_companion_clock_from_actual_source':True,'model_onsets_used_for_ratio':False,'reference_used':False,'automatic_publication_approved':False})
    return {'proposals':proposals,'review':review}
