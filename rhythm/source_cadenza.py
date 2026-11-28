"""Reconstruct provisional cadenza events from scan evidence, not a pitch list.

The resulting graph is a candidate: unclassified accidentals, clefs and printed
tuplet semantics remain reviewable. References, page numbers and expected
counts are never read by inference.
"""
import argparse,collections,copy,json,sys,xml.etree.ElementTree as ET
import math
from fractions import Fraction
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'scripts'),str(ROOT.parent/'homr'),str(ROOT.parent/'optimal-omr/scripts')]
from score_mapping import align
from source_assignment import assign,head_spans
from repair_octave import written_index
from ledger_pitch import read as read_ledger_pitch
from octave_lines import staff_lines
from octave_spans import detect as octave_detect
from flat_symbols import detect as flat_detect
from preserved_staff import capture as capture_preserved_staff,emit as emit_preserved_staff
from preserved_staff import scale_time
from homr.transformer.vocabulary import EncodedSymbol
from normalize_musicxml import normalize
from xml_events import analyze

def key_alter(step,fifths):
    return (1 if step in 'FCGDAEB'[:fifths] else 0) if fifths>=0 else (-1 if step in 'BEADGCF'[:-fifths] else 0)

def quarter_rest_evidence(gray,point,unit):
    x,y=point;xa=max(0,round(x-2*unit));xb=min(gray.shape[1],round(x+2*unit));ya=max(0,round(y-3*unit));yb=min(gray.shape[0],round(y+3*unit))
    ink=(gray[ya:yb,xa:xb]<160).astype(np.uint8)*255
    horizontal=cv2.morphologyEx(ink,cv2.MORPH_OPEN,np.ones((1,max(3,round(1.5*unit))),np.uint8))
    cleaned=cv2.subtract(ink,horizontal)
    cleaned=cv2.morphologyEx(cleaned,cv2.MORPH_CLOSE,np.ones((max(2,round(.2*unit)),1),np.uint8))
    _,_,stats,centers=cv2.connectedComponentsWithStats(cleaned)
    possible=[]
    for (xx,yy,w,h,area),(cx,cy) in zip(stats[1:],centers[1:]):
        if not .3*unit<w<1.7*unit or not 1.6*unit<h<3.5*unit:continue
        if abs(cx+xa-x)>unit or abs(cy+ya-y)>1.5*unit:continue
        # Stem fragments are thin. Quarter rests have several broad lobes.
        if area<.35*unit*unit:continue
        possible.append({'box':[xa+int(xx),ya+int(yy),int(w),int(h)],'area':int(area),
                         'center':[float(cx+xa),float(cy+ya)],'basis':'multi_lobed_tall_glyph_after_staff_line_removal'})
    return min(possible,key=lambda a:abs(a['center'][0]-x)) if possible else None

def tokens_with_context(voices,staffs,staves_per_system=2):
    out=[]
    for pi,voice in enumerate(voices,1):
        measure=1
        for ti,t in enumerate(voice):
            if 'barline' in t['rhythm'] or 'repeat' in t['rhythm']:
                measure+=1;continue
            point=t.get('image_coordinates');staff='2' if t['position'].startswith('lower') else '1'
            si=None
            if point is not None:
                x,y=point;options=[i for i in range(len(staffs)) if i%staves_per_system==int(staff)-1]
                if options:si=min(options,key=lambda i:abs(np.mean(staff_lines(staffs[i],x))-y))
            out.append({**t,'part':pi,'measure':measure,'token_index':ti,'staff':staff,'staff_index':si})
    return out

def build(image,primary,tokens,segmentation,beams,glyph_model=None,include_measured_tuplets=False):
    gray=cv2.imread(str(image),0);root=ET.parse(primary).getroot()
    if len(root.findall('part'))!=1 or root.findtext('part/measure/attributes/staves')!='2':
        raise ValueError('Grand-staff candidate reconstruction requires one two-staff part; other layouts remain unsupported.')
    tt=json.loads(tokens.read_text());notes,rejections=align(root,tt)
    if rejections:raise ValueError('Rejected note identity prevents cadenza reconstruction')
    staffs=segmentation['staffs'];heads=segmentation['heads'];unit=beams['unit']
    contexts=tokens_with_context(tt,staffs)
    spans=octave_detect(image,segmentation,2)
    assignments,source_context=assign(notes,segmentation,spans,gray,2,{1:0},written_index)
    byhead={a['head_id']:(notes[ni],a) for ni,a in assignments.items()}
    clefs=[c for c in contexts if c['rhythm'].startswith('clef_') and c['staff_index'] is not None]
    def active_clef(si,x):
        available=[c for c in clefs if c['staff_index']%2==si%2 and
                   (c['staff_index']<si or c['staff_index']==si and c['image_coordinates'][0]<=x+.3*unit)]
        if not available:return None
        c=max(available,key=lambda c:(c['staff_index'],c['image_coordinates'][0]))
        v=c['rhythm'].split('_')[1]
        return (v[0],int(v[1:]),0) if v[0] in 'GFC' and v[1:].isdigit() else None
    def active_key(mi):
        keys=[c for c in contexts if c['measure']<=mi and c['rhythm'].startswith('keySignature_')]
        return int(keys[-1]['rhythm'].split('_')[1]) if keys else 0
    selected=[]
    # Long physical beam groups are discoverable on any contour and interval.
    # Short beam fragments can join only the same overflowing source measure.
    for beam in beams['beams']:
        if beam['attack_count']<(3 if include_measured_tuplets else 4):continue
        group_heads=[hi for a in beam['attacks'] for hi in a['head_ids']]
        multiple_beam=False
        for other in ([] if beams.get('physical_beam_count_from_scan') else beams['beams']):
            if other['id']==beam['id']:continue
            other_heads={hi for a in other['attacks'] for hi in a['head_ids']}
            if len(set(group_heads)&other_heads)<.65*len(group_heads):continue
            lo=max(beam['x_start'],other['x_start']);hi=min(beam['x_end'],other['x_end'])
            if hi<=lo:continue
            x=(lo+hi)/2
            separation=abs((beam['slope']*x+beam['intercept'])-(other['slope']*x+other['intercept']))
            if .25*unit<separation<2*unit:multiple_beam=True
        if multiple_beam:continue
        nearby=[byhead[hi] for hi in group_heads if hi in byhead]
        borrowed_context=False
        if len(nearby)<2 and len(group_heads)>=4:
            # A decoder can omit a whole repeated group. Recover its location
            # only when independently matched heads immediately on both sides
            # agree on measure, physical staff, and logical voice.
            lo=min(heads[hi]['center'][0]for hi in group_heads);hi=max(heads[hi]['center'][0]for hi in group_heads)
            candidates=[(heads[k]['center'][0],n,a)for k,(n,a)in byhead.items()
                        if k not in group_heads and min(abs(heads[k]['center'][0]-lo),abs(heads[k]['center'][0]-hi))<6*unit
                        and abs(heads[k]['center'][1]-np.mean([heads[h]['center'][1]for h in group_heads]))<3*unit]
            left=[p for p in candidates if p[0]<lo];right=[p for p in candidates if p[0]>hi]
            if left and right:
                l=max(left,key=lambda p:p[0]);rr=min(right,key=lambda p:p[0])
                if (l[1]['measure'],l[1]['voice'],l[2]['staff_index'])==(rr[1]['measure'],rr[1]['voice'],rr[2]['staff_index']):
                    nearby=[(l[1],l[2]),(rr[1],rr[2])];borrowed_context=True
        if len(nearby)<max(2,.35*len(group_heads)):continue
        system_votes=collections.Counter(a['staff_index']//2 for n,a in nearby)
        system=system_votes.most_common(1)[0][0]
        if system_votes[system]<.75*len(nearby):continue
        si_votes=collections.Counter(a['staff_index'] for n,a in nearby if a['staff_index']//2==system)
        si=si_votes.most_common(1)[0][0]
        if (si//2)*2+1>=len(staffs):continue
        logical_voice=collections.Counter(n['voice']for n,a in nearby).most_common(1)[0][0]
        pair=[system*2,system*2+1]
        # A physical beam can connect notes printed on both staves. Keep a
        # shared logical voice/order while decoding each head with its local
        # printed staff and active clef. Staff centre is only used within the
        # already source-supported system, never across unrelated systems.
        physical_staff={hi:min(pair,key=lambda i:abs(heads[hi]['center'][1]-np.mean(staff_lines(staffs[i],heads[hi]['center'][0]))))for hi in group_heads}
        mixed=len(set(physical_staff.values()))>1
        ordered=sorted([(heads[hi]['center'][0],notesource['measure'])
                        for hi in group_heads if hi in byhead for notesource in [byhead[hi][0]]])
        attacks=[]
        counts=collections.Counter(a.get('physical_beam_count',1)for a in beam['attacks'])
        consistency=max(counts.values())/sum(counts.values()) if counts else 0
        for ai,attack in enumerate(beam['attacks']):
            count=attack.get('physical_beam_count',1)
            if count not in [1,2,3,4]:continue
            x=attack['stem_x']
            voted=[byhead[hi][0]['measure'] for hi in attack['head_ids'] if hi in byhead]
            mi=collections.Counter(voted).most_common(1)[0][0] if voted else min(ordered,key=lambda p:abs(p[0]-x))[1]
            clef=active_clef(si,x)
            if clef is None:continue
            decoded=[]
            for hi in attack['head_ids']:
                local_si=physical_staff[hi]if mixed else si
                local_clef=active_clef(local_si,x)
                if local_clef is None:continue
                head=heads[hi];geometry=read_ledger_pitch(head,staffs[local_si],local_clef,gray)
                wi=None if geometry is None else (geometry['index'],geometry['residual'],geometry['raw_index'])
                if wi is None:continue
                index=wi[0];step='CDEFGAB'[index%7];octave=index//7
                scope=head_spans(head['center'],local_si,spans)
                shift=spans[scope[0]]['octaves'] if len(scope)==1 else 0
                matched=byhead.get(hi)
                decoded.append({'head_id':hi,'center':head['center'],'step':step,'written_octave':octave,
                                'octave':octave+shift,'geometry_residual':wi[1],'clef':local_clef,
                                'staff_index':local_si,'staff':str(local_si%2+1),
                                'pitch_geometry_evidence':geometry['evidence'],
                                'octave_shift':shift,'octave_scope':scope,
                                'model':None if matched is None else {'step':matched[0]['step'],'alter':matched[0]['alter'],
                                         'octave':matched[0]['octave'],'token_index':matched[0]['token']['token_index'],
                                         'assignment_margin':matched[1]['assignment_margin']}})
            if not decoded:continue
            local_si=decoded[0]['staff_index']
            attacks.append({'x':x,'measure':mi,'staff':str(local_si%2+1),'staff_index':local_si,
                            'source_rail_y':float(beam['slope']*x+beam['intercept']),
                            'system_index':system,'logical_voice':logical_voice,
                            'cross_staff_beam':mixed,
                            'identity_context_from_adjacent_source_heads':borrowed_context,
                            'beam_id':beam['id'],'attack_index':ai,'heads':decoded,
                            'beam_group_consistency':consistency,
                            'stem_direction':collections.Counter(h['stem_direction'] for h in attack['heads']).most_common(1)[0][0],
                            'physical_beam_count':count,
                            'duration':str(Fraction(1,2**count)),
                            'type':{1:'eighth',2:'16th',3:'32nd',4:'64th'}[count]})
        selected.extend(attacks)
    # Different raw components can still reach the same physical stem via
    # different fitted slopes. A source head must not inflate the candidate
    # count or be emitted a second time. Prefer a consistent physical stack.
    owners={};discarded=[]
    for a in selected:
        quality=(a['beam_group_consistency'],len(a['heads']),-a['beam_id'])
        for h in a['heads']:
            old=owners.get(h['head_id'])
            if old is None or quality>old[0]:owners[h['head_id']]=(quality,a)
    unique=[]
    for a in selected:
        kept=[h for h in a['heads']if owners[h['head_id']][1] is a]
        for h in a['heads']:
            if h not in kept:discarded.append({'head_id':h['head_id'],'beam_id':a['beam_id'],
                  'kept_beam_id':owners[h['head_id']][1]['beam_id'],'reason':'duplicate_physical_head_hypothesis'})
        if kept:unique.append({**a,'heads':kept})
    selected=unique
    # Discover target measures using overflowing model events AND a long
    # source-supported run. Neither a fixed count nor a known page is used.
    stats,events=analyze(primary);bymeasure=collections.defaultdict(list)
    for a in selected:bymeasure[a['measure']].append(a)
    targets=[]
    meter=Fraction(4)
    continuation_measures={}
    for mi,attacks in sorted(bymeasure.items()):
        times=[t for t in stats['time_changes'] if t['measure_index']<=mi and t['beats'] and t['beat_type']]
        if times:meter=Fraction(int(times[-1]['beats'])*4,int(times[-1]['beat_type']))
        current=[e for e in events if e['measure_index']==mi and not e['rest']]
        if not current:continue
        end=max(Fraction(e['onset'])+Fraction(e['duration']) for e in current)
        physical_counts=collections.Counter(a['staff'] for a in attacks)
        lengths=collections.defaultdict(Fraction)
        for a in attacks:lengths[a['staff']]+=Fraction(a['duration'])
        physical_written_length=max(lengths.values())
        if max(end,physical_written_length)<=meter*Fraction(3,2) or max(physical_counts.values())<16:continue
        targets.append(mi)
    # An overflowing source-supported free-cadenza candidate can continue on
    # the next system as many short beam groups. Require a confirmed physical
    # octave-line continuation, the same logical voice, and a substantial
    # source run. A short beam alone never establishes free-time semantics.
    for mi,attacks in sorted(bymeasure.items()):
        if mi in targets or mi-1 not in targets:continue
        before=bymeasure.get(mi-1,[])
        if len(attacks)<2:continue
        connected=False
        for old in before:
            for now in attacks:
                if now['logical_voice']!=old['logical_voice']or now['staff_index']!=old['staff_index']+2:continue
                if any(s['confirmed']and s['staff_index']==old['staff_index']and s.get('continuation_to_staff')==now['staff_index']
                       and any(next_span['confirmed']and next_span['staff_index']==now['staff_index']
                               and next_span['x_start']-.5*unit<=now['x']<=next_span['x_end']+.35*unit for next_span in spans)
                       for s in spans):
                    connected=True;break
            if connected:break
        if connected:targets.append(mi);continuation_measures[mi]=mi-1
    targets.sort()
    measured={};measured_analysis=None
    if include_measured_tuplets:
        from measured_tuplets import plan as plan_measured_tuplets
        measured_analysis=plan_measured_tuplets(image,beams,notes,byhead,stats,events,selected)
        for proposal in measured_analysis['proposals']:
            mi=proposal['measure']
            if mi in targets and proposal.get('mode')!='parallel_source_companion':continue
            expected={h for g in proposal['groups']for h in g['head_ids']}
            decoded={h['head_id']for a in selected if a['measure']==mi and a['beam_id']in proposal['beam_ids']for h in a['heads']}
            if decoded!=expected:continue
            measured[mi]=proposal
            if mi not in targets:targets.append(mi)
            continuation_measures.pop(mi,None)
        # An actual measured group cannot seed a later free-time extension.
        for child,parent in sorted(list(continuation_measures.items())):
            if parent in measured or parent not in targets:
                continuation_measures.pop(child);targets.remove(child)
        targets.sort()
        for a in selected:
            proposal=measured.get(a['measure'])
            if proposal and a['beam_id']in proposal['beam_ids']:
                a.update(duration=proposal['quarter_duration'],measured_tuplet={
                    'actual_notes':proposal['actual_notes'],'normal_notes':proposal['normal_notes'],
                    'written_quarter_value':proposal['written_quarter_value']})
                if proposal.get('mode')=='sequential_staff_handoff':
                    a.update(logical_voice=proposal['voice'],cross_staff_beam=True,
                             measured_staff_handoff=True)
            elif proposal and a['beam_id']in proposal.get('source_companion_beam_ids',[]):
                a.update(duration=proposal['written_quarter_value'],measured_companion=True)
        selected=[a for a in selected if a['measure']not in measured or a['beam_id']in measured[a['measure']].get('reconstruction_beam_ids',measured[a['measure']]['beam_ids'])]
    selected=[a for a in selected if a['measure'] in targets]
    # Associate scan flats one-to-one to a head to avoid attaching a fingering
    # or a preceding note's stem to an arbitrary later note.
    flats=flat_detect(gray,unit,heads);pairs=[]
    for fi,flat in enumerate(flats):
        for a in selected:
            for h in a['heads']:
                hx,hy=h['center'];dx=hx-flat['stem_x'];dy=hy-flat['pitch_y']
                if not .6*unit<dx<3.5*unit or abs(dy)>.65*unit:continue
                pairs.append((abs(dy)/unit+.15*dx/unit,fi,h['head_id'],flat))
    used_flats=set();used_heads=set();explicit={}
    for cost,fi,hi,flat in sorted(pairs,key=lambda p:p[0]):
        if fi in used_flats or hi in used_heads:continue
        used_flats.add(fi);used_heads.add(hi);explicit[hi]=flat
    # Carry a visually established accidental per written staff/octave,
    # rather than treating every absent decoder lift as a natural sign.
    review=[];classified={};shape_owned={}
    for a in selected:
        si=a['staff_index'];other=(si//2)*2+(1 if si%2==0 else 0)
        if other>=len(staffs):continue
        for h in a['heads']:
            x,y=h['center'];own=abs(y-np.mean(staff_lines(staffs[si],x)))
            alternative=abs(y-np.mean(staff_lines(staffs[other],x)))
            if alternative+2*unit<own:
                review.append({'head_id':h['head_id'],'measure':a['measure'],
                    'assigned_staff_index':si,'nearer_staff_index':other,
                    'reason':'cross_staff_geometry_requires_voice_and_clef_reconstruction'})
    if glyph_model is not None:
        sys.path.insert(0,str(ROOT/'accidental-cnn'))
        from glyph_reader import GlyphReader
        left_boundaries={}
        for si in sorted({a['staff_index']for a in selected}):
            ordered=sorted((a for a in selected if a['staff_index']==si),key=lambda a:a['x'])
            for before,now in zip(ordered,ordered[1:]):
                left=max(h['center'][0]for h in before['heads'])-.3*unit
                # At a beam-group boundary the preceding root's stem/beam
                # corner can look exactly like a natural sign in the wide
                # crop. Its measured physical stem is part of that preceding
                # event, so keep it outside the next accidental window.
                if before['beam_id']!=now['beam_id']:
                    left=max(left,before['x']+.15*unit)
                for h in now['heads']:
                    if left<h['center'][0]-.65*unit:left_boundaries[h['head_id']]=left
        # Interleaved crossed lines can put a companion's simultaneous head
        # so close that the general previous-head bound has no usable gap.
        # Retain the preceding physical attack on THIS rail as a fallback;
        # otherwise the wide window includes its real stem/beam corner.
        for bid in sorted({a['beam_id']for a in selected}):
            ordered=sorted((a for a in selected if a['beam_id']==bid),key=lambda a:a['x'])
            for before,now in zip(ordered,ordered[1:]):
                if not now.get('cross_staff_beam')or before['staff_index']!=now['staff_index']:continue
                left=max(max(h['center'][0]for h in before['heads'])-.3*unit,before['x']+.15*unit)
                for h in now['heads']:
                    if h['head_id']not in left_boundaries and left<h['center'][0]-.65*unit:left_boundaries[h['head_id']]=left
        classified=GlyphReader(glyph_model).read(gray,heads,unit,left_boundaries)
        from source_glyph_ownership import read as read_owned_glyphs
        shape_owned=read_owned_glyphs(gray,selected,unit,left_boundaries)
        for hi,proof in shape_owned.items():
            previous=classified[hi]
            classified[hi]={**previous,'kind':proof['kind'],'alter':proof['alter'],
                'isolated_source_shape':proof,'basis':proof['basis'],
                'original_head_window_cnn':previous,'shape_overrides_head_window':previous['kind']!=proof['kind']}
        from fingering_competitor import reject_proposal as fingering_collision
        for a in selected:
            for h in a['heads']:
                hi=h['head_id'];v=classified[hi]
                if hi in shape_owned or v['kind']not in ['double_sharp']:continue
                proof=fingering_collision(gray,h,heads,unit,left_boundaries.get(hi),v['kind'])
                if proof is not None:
                    classified[hi]={**v,'kind':'unknown','alter':None,'original_head_window_cnn':v,'source_fingering_collision':proof,
                                    'basis':'accidental_rejected_because_actual_component_is_another_notes_fingering'}
        # Damaged scans can erase most of a natural's thin stems while
        # retaining two crossbars and their asymmetric stem fragments. This
        # topology reader requires actual independent fragments; it does not
        # accept the CNN's uncertain next-best label alone.
        from broken_natural import read as read_broken_natural
        for a in selected:
            for h in a['heads']:
                hi=h['head_id'];v=classified[hi]
                if v['kind']!='unknown'or v['proposed_kind']!='natural':continue
                proof=read_broken_natural(gray,h['center'],unit,left_boundaries.get(hi))
                if proof is not None:
                    classified[hi]={**v,'kind':'natural','alter':0,'damaged_glyph_topology':proof,
                        'basis':'actual_asymmetric_natural_fragments_with_uncertain_cnn_agreement',
                        'cnn_score_below_threshold':True}
    # Visible accidentals in an initial sustained chord can affect a later
    # crossed-staff note. Recover a fused chord head's actual ink lobes before
    # using its glyph; decoder alters alone never seed accidental state.
    prefix_evidence=[];prefix_by_measure=collections.defaultdict(list)
    if glyph_model is not None:
        from source_lobes import locate as source_lobes
        prefix_candidates=[]
        for mi in targets:
            aa=[a for a in selected if a['measure']==mi]
            system=min(a['system_index']for a in aa);first=min(a['x']for a in aa if a['system_index']==system)
            matched_prefix=[]
            for hi,(note,assignment) in byhead.items():
                point=heads[hi]['center']
                if note['measure']!=mi or assignment['staff_index']//2!=system:continue
                hand=[a for a in aa if a['staff_index']==assignment['staff_index']]
                if not hand:continue
                first_local=min(a['x']for a in hand)
                if point[0]>first_local+1.5*unit:continue
                if note['duration']=='0':continue
                # Prefix notes must precede the first reconstructed event or
                # be a simultaneous other-voice chord, never an interior note.
                selected_here={h['head_id']for a in aa for h in a['heads']}
                if hi in selected_here:continue
                matched_prefix.append((hi,assignment['staff_index']))
            for hi,si in matched_prefix:
                x0=heads[hi]['center'][0]
                for ci,candidate in enumerate(heads):
                    if abs(candidate['center'][0]-x0)>.5*unit:continue
                    if abs(candidate['center'][1]-np.mean(staff_lines(staffs[si],x0)))>6*unit:continue
                    for lobe in source_lobes(gray,candidate,unit):
                        clef=active_clef(si,lobe['center'][0]);geometry=read_ledger_pitch(lobe,staffs[si],clef,gray)
                        if geometry is None:continue
                        prefix_candidates.append({'head_id':ci,'staff_index':si,'staff':str(si%2+1),
                            'measure':mi,'system_index':system,'center':lobe['center'],'lobe':lobe,'geometry':geometry})
        # De-duplicate lobes discovered through several neighbouring chord members.
        unique={}
        for p in prefix_candidates:unique[(p['measure'],p['staff_index'],p['head_id'],round(p['center'][1],1))]=p
        prefix_candidates=list(unique.values())
        values=GlyphReader(glyph_model).read(gray,prefix_candidates,unit)
        for i,p in enumerate(prefix_candidates):
            v=values[i];p['visible_glyph_classifier']=v
            index=p['geometry']['index'];p.update(step='CDEFGAB'[index%7],written_octave=index//7)
            scope=head_spans(p['center'],p['staff_index'],spans)
            p['octave']=index//7+(spans[scope[0]]['octaves']if len(scope)==1 else 0)
            prefix_evidence.append(p)
            if v['kind']not in ['none','unknown']:prefix_by_measure[p['measure']].append(p)
    states={}
    for mi in targets:
        state=dict(states.get(continuation_measures.get(mi),{}));fifths=active_key(mi)
        for p in prefix_by_measure[mi]:state[(p['staff'],p['step'],p['written_octave'],p['octave']-p['written_octave'])]=p['visible_glyph_classifier']['alter']
        ordered_attacks=sorted([a for a in selected if a['measure']==mi],key=lambda a:(a.get('system_index',a['staff_index']//2),a['x'],a['staff']))
        for a in ordered_attacks:
            for h in a['heads']:
                # Keep written register and ottava context separately. A
                # later unshifted G5 must not inherit a prior shifted G4's
                # accidental merely because their sounding pitches coincide.
                key=(h.get('staff',a['staff']),h['step'],h['written_octave'],h['octave_shift'])
                glyph=explicit.get(h['head_id']);model=h['model'];base=key_alter(h['step'],fifths)
                visible=classified.get(h['head_id'])
                if visible is not None:h['visible_glyph_classifier']=visible
                if visible is not None and visible['kind'] not in ['none','unknown']:
                    alter=visible['alter'];state[key]=alter;basis='classified_actual_scan_accidental'
                    h['accidental_glyph']=visible
                    if glyph is not None and alter!=-1:
                        review.append({'head_id':h['head_id'],'measure':mi,'reason':'glyph_classifier_disagrees_with_flat_geometry'})
                elif glyph is not None and (visible is None or visible['kind']=='unknown'):
                    weak=visible is not None and visible['probabilities'].get('flat',0)<.15
                    if weak:
                        alter=state.get(key,base);basis='unconfirmed_flat_geometry_conflicts_with_visible_scan_classifier'
                        review.append({'head_id':h['head_id'],'measure':mi,'reason':'flat_geometry_low_classifier_support_not_applied'})
                    else:
                        alter=-1;state[key]=alter;basis='visible_flat_counter_and_ascender'
                        h['accidental_glyph']=glyph
                elif key in state:
                    alter=state[key];basis='same_measure_written_pitch_accidental_state'
                elif model and model['step']==h['step'] and model['alter']!=base and (visible is None or visible['kind']=='unknown'):
                    alter=base;basis='unconfirmed_decoder_nonkey_alter_not_propagated'
                    review.append({'head_id':h['head_id'],'measure':mi,'reason':'nonkey_alter_without_classified_scan_glyph'})
                else:alter=base;basis='active_key_signature'
                if visible is not None and visible['kind']=='unknown':
                    review.append({'head_id':h['head_id'],'measure':mi,'reason':'unknown_visible_accidental_requires_review'})
                if glyph is not None and visible is not None and visible['kind']=='none':
                    review.append({'head_id':h['head_id'],'measure':mi,'reason':'flat_geometry_disagrees_with_classified_no_glyph'})
                h.update(alter=alter,accidental_basis=basis)
                if h['geometry_residual']>.45:review.append({'head_id':h['head_id'],'measure':mi,'reason':'pitch_lattice_boundary'})
        states[mi]=dict(state)
    # Preserve real source rests and clef changes; remove a spurious rest only
    # when physical glyph evidence fails, and retain that decision for review.
    extra=[];rest_decisions=[]
    for token in contexts:
        if token['measure'] not in targets or token['image_coordinates'] is None:continue
        if not any(a['measure']==token['measure'] and a['staff']==token['staff'] for a in selected):continue
        if token['rhythm'].startswith('rest_'):
            symbol=EncodedSymbol(**{k:token[k] for k in ['rhythm','pitch','lift','articulation','slur','position']})
            duration=symbol.get_duration();written=duration.base_duration*4
            for i in range(duration.dots):written+=duration.base_duration*4/Fraction(2**(i+1))
            evidence=None
            if duration.kern==4:evidence=quarter_rest_evidence(gray,token['image_coordinates'],unit)
            accepted=duration.kern!=4 or evidence is not None
            rest_decisions.append({'token_index':token['token_index'],'measure':token['measure'],'staff':token['staff'],
                                   'accepted':accepted,'source_evidence':evidence,'rhythm':token['rhythm'],
                                   'coordinates':token['image_coordinates']})
            if accepted:extra.append({'kind':'rest','token':token,'duration':str(written),'type':{1:'whole',2:'half',4:'quarter',8:'eighth'}.get(duration.kern),'dots':duration.dots})
            else:review.append({'token_index':token['token_index'],'measure':token['measure'],'reason':'model_rest_without_confirmed_quarter_rest_glyph'})
        elif token['rhythm'].startswith('clef_'):extra.append({'kind':'clef','token':token})
    # Nonbeam notes after/before the discovered run remain model-derived
    # events, with their actual source identity and duration retained.
    selected_ids={h['head_id'] for a in selected for h in a['heads']}
    chord_root=None
    for ni,n in enumerate(notes):
        if not n['chord']:chord_root=ni
        if n['measure'] not in targets:continue
        assignment=assignments.get(ni)
        if assignment and assignment['head_id'] in selected_ids:continue
        point=n['token'].get('image_coordinates')
        if point is None:continue
        hand=[a for a in selected if a['measure']==n['measure'] and a['staff']==n['staff']]
        if not hand:continue
        si=hand[0]['staff_index'];x=point[0]
        # A cross-staff run occupies its whole source system span. A decoder
        # note in that span is not a prefix merely because its claimed
        # physical staff has already handed the run to the other staff.
        extent=hand
        crossed=[a for a in selected if a['measure']==n['measure']and a.get('cross_staff_beam')
                 and a['system_index']==si//2]
        if crossed:extent=crossed
        earliest=min(a['x']for a in extent)
        simultaneous_other_voice=(Fraction(n['onset'])==0 and x<=earliest+unit
            and n['voice']not in{a['logical_voice']for a in extent}
            and not any(h['staff']==n['staff']and abs(h['center'][0]-x)<1.5*unit for a in extent for h in a['heads']))
        if earliest-unit<x<max(a['x'] for a in extent)+unit and not simultaneous_other_voice:
            review.append({'token_index':n['token']['token_index'],'measure':n['measure'],'reason':'unmatched_model_note_inside_run'});continue
        extra.append({'kind':'preserved_note','token':{**n['token'],'measure':n['measure'],'staff':n['staff'],
                                                   'staff_index':si,'part':n['part']},
                      'node_xml':ET.tostring(n['node'],encoding='unicode'),'duration':n['duration'],
                      'source_chord_group':chord_root,'source_note_order':ni,'source_onset':n['onset'],
                      'source_voice':n['voice'],'grace':n['grace'],'chord':n['chord']})
    reconstructed={mi:{a['staff'] for a in selected if a['measure']==mi}for mi in targets}
    untouched=capture_preserved_staff(root,targets,reconstructed)
    for stream in untouched.values():
        review.append({'measure':stream['measure'],'staff':stream['staff'],
                       'reason':'single_hand_reconstruction_keeps_baseline_accompaniment_not_source_certified'})
    result={'source':str(image),'primary':str(primary),'targets':targets,'attacks':selected,'extra_events':extra,
            'octave_spans':spans,'flat_symbols':flats,'rest_decisions':rest_decisions,'review':review,
            'preserved_staffs':untouched,
            'source_prefix_accidental_evidence':prefix_evidence,
            'source_owned_accidental_shapes':list(shape_owned.values()),
            'source_system_continuation_measures':continuation_measures,
            'measured_tuplet_measures':measured,'measured_tuplet_analysis':measured_analysis,
            'discarded_duplicate_beam_head_hypotheses':discarded,
            'reference_used_for_inference':False,'timing_policy':'provisional_free_cadenza_source_beam_written_values_no_performance_seconds',
            'automatic_publication_approved':False,'fixed_tuplet_ratio_claimed':bool(measured),
            'measured_tuplet_ratios':[{'measure':mi,'actual':p['actual_notes'],'normal':p['normal_notes']}for mi,p in measured.items()]}
    from source_prefix_chords import repair as repair_prefix_chords
    return repair_prefix_chords(result,notes,assignments,gray,unit)

def add(parent,tag,text=None,**attributes):
    child=ET.SubElement(parent,tag,attributes)
    if text is not None:child.text=str(text)
    return child

def export_candidate(graph,output):
    """Write physical event order with explicit free-time editorial policy.

    Durations are written-value placeholders. No wall-clock timing or fixed
    tuplet scaling is asserted. Octave shift directions retain written layout
    while pitch data holds performed pitches, per MusicXML 4.0 semantics.
    """
    primary=Path(graph['primary']);root=ET.parse(primary).getroot();part=root.find('part');measures=part.findall('measure')
    _,before=analyze(primary);measure_audits=[];division=1;meter=None
    # A score generated with triplet divisions may not exactly represent a
    # newly recovered 16th/32nd/64th. Rescale the complete XML time grid and
    # copied nodes together; sounding durations outside targets stay exact.
    scale=1;source_division=1
    for mi,measure in enumerate(measures,1):
        for aa in measure.findall('attributes'):
            if aa.findtext('divisions'):source_division=int(aa.findtext('divisions'))
        for a in graph['attacks']:
            if a['measure']==mi:scale=math.lcm(scale,(Fraction(a['duration'])*source_division).denominator)
    scale_time(root,scale);division=scale
    identification=root.find('identification')
    if identification is None:identification=ET.SubElement(root,'identification')
    misc=identification.find('miscellaneous')
    if misc is None:misc=add(identification,'miscellaneous')
    if graph.get('measured_tuplet_measures'):
        add(misc,'miscellaneous-field','Measured tuplets follow actual printed digit, companion source attacks and meter; exact durations are quarter-note units. Separate free-cadenza candidates retain written-value placeholders. No performance seconds are claimed.',name='source-timing-policy')
    else:
        add(misc,'miscellaneous-field','Experimental source-graph cadenza reconstruction. Cue durations follow source beam counts and express written order only; no fixed performance duration or tuplet ratio is inferred.',name='cadenza-timing-policy')
    targets=set(graph['targets'])
    def octave_direction(measure,scope,staff,stop=False):
        direction=add(measure,'direction',placement='above' if scope['direction']==1 else 'below')
        dt=add(direction,'direction-type')
        add(dt,'octave-shift',type='stop' if stop else 'down' if scope['direction']==1 else 'up',size='8',number=staff)
        add(direction,'staff',staff)
    for mi,measure in enumerate(measures,1):
        for attributes in measure.findall('attributes'):
            if attributes.findtext('divisions'):division=int(attributes.findtext('divisions'))
            if attributes.find('time') is not None and attributes.find('time/senza-misura') is None:meter=copy.deepcopy(attributes.find('time'))
        if mi not in targets:continue
        measured=graph.get('measured_tuplet_measures',{}).get(mi,graph.get('measured_tuplet_measures',{}).get(str(mi)))
        old_attributes=[]
        for aa in measure.findall('attributes'):
            for child in aa:
                if child.tag not in {'time','clef'}:old_attributes.append(copy.deepcopy(child))
        prints=[copy.deepcopy(p) for p in measure.findall('print')]
        old_barlines=[copy.deepcopy(p) for p in measure.findall('barline')]
        measure[:]=[];measure.set('implicit','yes')
        for p in prints:measure.append(p)
        attributes=add(measure,'attributes')
        for child in old_attributes:attributes.append(child)
        if measured:
            if meter is not None:attributes.append(copy.deepcopy(meter))
        else:
            time=add(attributes,'time',**{'print-object':'no'});add(time,'senza-misura')
        span_changes=[];timeline={};ends={}
        if any(a.get('cross_staff_beam') for a in graph['attacks'] if a['measure']==mi):
            from cross_staff_export import emit as emit_cross_staff
            timeline,ends,span_changes=emit_cross_staff(measure,attributes,graph,mi,division,scale)
        else:
            for staff in ['1','2']:
                untouched=graph.get('preserved_staffs',{}).get(f'{mi}:{staff}')
                if untouched is not None:
                    if untouched['initial_clef_xml']:
                        cc=ET.fromstring(untouched['initial_clef_xml']);cc.set('print-object','no');attributes.append(cc)
                    cursor,endpoint,events=emit_preserved_staff(measure,untouched,division,scale)
                    timeline[staff]=events;ends[staff]=str(endpoint)
                    if staff=='1'and cursor>0:add(add(measure,'backup'),'duration',int(cursor*division))
                    continue
                attacks=[a for a in graph['attacks'] if a['measure']==mi and a['staff']==staff]
                extras=[e for e in graph['extra_events'] if e['token']['measure']==mi and e['token']['staff']==staff]
                items=[{'kind':'attack','data':a,'order':(a['staff_index'],a['x'])} for a in attacks]
                items.extend({'kind':e['kind'],'data':e,'order':(e['token']['staff_index'],e['token']['image_coordinates'][0])} for e in extras)
                items.sort(key=lambda e:e['order'])
                # Group copied chord members by their actual XML root identity,
                # not coordinates: chord tones can have different source x values.
                grouped=[];chords={}
                for item in items:
                    if item['kind']!='preserved_note' or 'source_chord_group' not in item['data']:
                        grouped.append(item);continue
                    identity=item['data']['source_chord_group']
                    if identity not in chords:
                        group={**item,'members':[]};chords[identity]=group;grouped.append(group)
                    chords[identity]['members'].append(item['data'])
                items=grouped
                # Start the voice with the actual source clef of the first head.
                # Mid-run changes are emitted below at their source-event position.
                if attacks:
                    first=min(attacks,key=lambda a:(a['staff_index'],a['x']))
                    sign,line,oct=first['heads'][0]['clef']
                    clef=add(attributes,'clef',number=staff,**{'print-object':'no'});add(clef,'sign',sign);add(clef,'line',line)
                cursor=Fraction(0);voice='1' if staff=='1' else '5';events=[];current_scope=None
                beam_attacks=collections.defaultdict(list)
                for a in attacks:beam_attacks[a['beam_id']].append(a)
                for bid,aa in beam_attacks.items():aa.sort(key=lambda a:a['x'])
                for item in items:
                    kind=item['kind'];data=item['data']
                    if kind=='clef':
                        value=data['token']['rhythm'].split('_')[1]
                        aa=add(measure,'attributes');cc=add(aa,'clef',number=staff);add(cc,'sign',value[0]);add(cc,'line',value[1:])
                        events.append({'kind':'clef','onset':str(cursor),'value':value});continue
                    if kind=='attack':
                        scopes={tuple(h['octave_scope']) for h in data['heads']}
                        scope_id=next(iter(scopes))[0] if len(scopes)==1 and len(next(iter(scopes)))==1 else None
                        if current_scope!=scope_id:
                            if current_scope is not None:octave_direction(measure,graph['octave_spans'][current_scope],staff,True)
                            if scope_id is not None:octave_direction(measure,graph['octave_spans'][scope_id],staff)
                            span_changes.append({'staff':staff,'onset':str(cursor),'from':current_scope,'to':scope_id})
                            current_scope=scope_id
                        aa=beam_attacks[data['beam_id']];index=next(i for i,a in enumerate(aa) if a is data)
                        beam_value='begin' if index==0 else 'end' if index==len(aa)-1 else 'continue'
                        for hi,head in enumerate(sorted(data['heads'],key=lambda h:(h['octave'],'CDEFGAB'.index(h['step'])))):
                            note=add(measure,'note')
                            if hi:add(note,'chord')
                            pp=add(note,'pitch');add(pp,'step',head['step'])
                            if head['alter']:add(pp,'alter',head['alter'])
                            add(pp,'octave',head['octave'])
                            value=Fraction(data['duration'])*division
                            if value.denominator!=1:raise ValueError('Original MusicXML divisions cannot represent written value')
                            add(note,'duration',int(value));add(note,'voice',voice)
                            if data.get('measured_tuplet')or data.get('measured_companion'):add(note,'type',data['type'])
                            else:add(note,'type',data['type'],size='cue')
                            if data.get('measured_tuplet'):
                                tuplet=data['measured_tuplet'];tm=add(note,'time-modification')
                                add(tm,'actual-notes',tuplet['actual_notes']);add(tm,'normal-notes',tuplet['normal_notes']);add(tm,'normal-type',data['type'])
                            add(note,'stem',data['stem_direction']);add(note,'staff',staff)
                            # Beam notation belongs to the attack's root note.
                            # Repeating begin/end on each chord tone causes some
                            # importers to build nested invalid chord/beam trees.
                            if hi==0:
                                for level in range(1,data.get('physical_beam_count',1)+1):
                                    left=index>0 and aa[index-1].get('physical_beam_count',1)>=level
                                    right=index+1<len(aa) and aa[index+1].get('physical_beam_count',1)>=level
                                    value='continue' if left and right else 'end' if left else 'begin' if right else ('forward hook' if index==0 else 'backward hook')
                                    add(note,'beam',value,number=str(level))
                            if hi==0 and data.get('measured_tuplet')and index in[0,len(aa)-1]:
                                notation=add(note,'notations')
                                if index==0:add(notation,'tuplet',type='start',number='1',bracket='no',**{'show-number':'actual'})
                                if index==len(aa)-1:add(notation,'tuplet',type='stop',number='1')
                        events.append({'kind':'attack','onset':str(cursor),'duration':data['duration'],
                                       'heads':[h['head_id'] for h in data['heads']],'beam_id':data['beam_id']})
                        cursor+=Fraction(data['duration'])
                    elif kind=='rest':
                        if current_scope is not None:
                            octave_direction(measure,graph['octave_spans'][current_scope],staff,True);current_scope=None
                        note=add(measure,'note');add(note,'rest');value=Fraction(data['duration'])*division
                        if value.denominator!=1:raise ValueError('Rest duration is not representable')
                        add(note,'duration',int(value));add(note,'voice',voice);add(note,'type',data['type'])
                        for _ in range(data['dots']):add(note,'dot')
                        add(note,'staff',staff)
                        if 'fermata' in data['token']['articulation']:add(add(note,'notations'),'fermata')
                        events.append({'kind':'rest','onset':str(cursor),'duration':data['duration'],
                                       'token_index':data['token']['token_index']});cursor+=Fraction(data['duration'])
                    elif kind=='preserved_note':
                        if current_scope is not None:
                            octave_direction(measure,graph['octave_spans'][current_scope],staff,True);current_scope=None
                        members=sorted(item.get('members',[data]),key=lambda d:d.get('source_note_order',0))
                        if ET.fromstring(members[0]['node_xml']).find('chord') is not None:
                            raise ValueError('Preserved chord root is missing; candidate requires review')
                        for member in members:
                            note=scale_time(ET.fromstring(member['node_xml']),scale);measure.append(note)
                            events.append({'kind':'preserved_note','onset':str(cursor),'duration':member['duration'],
                                           'token_index':member['token']['token_index'],
                                           'chord':note.find('chord') is not None,'grace':note.find('grace') is not None})
                        if not members[0].get('grace',False):cursor+=Fraction(members[0]['duration'])
                if current_scope is not None:octave_direction(measure,graph['octave_spans'][current_scope],staff,True)
                timeline[staff]=events;ends[staff]=str(cursor)
                if staff=='1'and cursor>0:add(add(measure,'backup'),'duration',int(cursor*division))
        for bar in old_barlines:measure.append(bar)
        if not measured and mi<len(measures) and mi+1 not in targets and meter is not None:
            nextm=measures[mi];aa=nextm.find('attributes')
            if aa is None:aa=ET.Element('attributes');nextm.insert(0,aa)
            if aa.find('time') is None:
                restore=copy.deepcopy(meter);restore.set('print-object','no');aa.append(restore)
        measure_audits.append({'measure':mi,'timeline':timeline,'voice_end_placeholders':ends,
                               'timing_mode':'measured_tuplets'if measured else'free_cadenza_placeholders',
                               'voice_end_placeholders_equal':len(set(ends.values()))==1,'octave_scope_changes':span_changes})
    output.parent.mkdir(parents=True,exist_ok=True)
    raw=output.with_suffix('.raw.musicxml');ET.ElementTree(root).write(raw,encoding='utf-8',xml_declaration=True)
    normalize(raw,output);raw.unlink()
    # The normalizer adds courtesy accidentals. For an untouched staff retain
    # its original visible accidental nodes as well as its notes and timing.
    if graph.get('preserved_staffs'):
        normalized=ET.parse(output);normalized_measures=normalized.getroot().findall('part/measure')
        for stream in graph['preserved_staffs'].values():
            originals=[ET.fromstring(e['node_xml']) for e in stream['events'] if e['kind']=='note']
            copied=[n for n in normalized_measures[stream['measure']-1].findall('note') if n.findtext('staff','1')==stream['staff']]
            if len(originals)!=len(copied):raise ValueError('Untouched staff note count changed')
            for original,node in zip(originals,copied):
                for aa in node.findall('accidental'):node.remove(aa)
                aa=original.find('accidental')
                if aa is not None:
                    following=next((i for i,c in enumerate(node) if c.tag in ['time-modification','stem','notehead','staff','beam','notations','lyric']),len(node))
                    node.insert(following,copy.deepcopy(aa))
        normalized.write(output,encoding='utf-8',xml_declaration=True)
    _,after=analyze(output)
    def outside(events):return [{k:v for k,v in e.items() if k!='accidental'} for e in events if e['measure_index'] not in targets]
    assert outside(before)==outside(after)
    result={'output':str(output),'changed_measures':sorted(targets),'measures':measure_audits,
            'all_other_measures_musical_events_identical':True,'automatic_publication_approved':False,
            'remaining_review':graph['review'],'performance_seconds':None,'fixed_tuplet_ratio_claimed':bool(graph.get('measured_tuplet_measures')),
            'measured_tuplet_ratios':graph.get('measured_tuplet_ratios',[]),
            'timing_policy':'source_backed_measured_tuplets_and_separate_free_cadenza_placeholders'if graph.get('measured_tuplet_measures')else'free_cadenza_source_beam_written_values_are_placeholders_not_fixed_performance_time'}
    output.with_suffix('.reconstruction-audit.json').write_text(json.dumps(result,indent=2));return result

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('case',type=Path);ap.add_argument('--segmentation',type=Path,required=True);ap.add_argument('--beams',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--musicxml',type=Path);ap.add_argument('--glyph-model',type=Path);args=ap.parse_args()
    a=build(args.case/'source.png',args.case/'source.musicxml',args.case/'tokens.json',json.loads(args.segmentation.read_text()),json.loads(args.beams.read_text()),args.glyph_model)
    args.out.parent.mkdir(parents=True,exist_ok=True);args.out.write_text(json.dumps(a,indent=2))
    if args.musicxml:export_candidate(a,args.musicxml)
    print(json.dumps({'targets':a['targets'],'attacks':collections.Counter((a['measure'],a['staff']) for a in a['attacks']).__repr__(),
                      'heads':len([h for a in a['attacks'] for h in a['heads']]),'extra_events':len(a['extra_events']),
                      'rest_decisions':a['rest_decisions'],'review':collections.Counter(d['reason'] for d in a['review'])},indent=2))
