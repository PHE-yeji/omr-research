"""Source-based complete timelines with numbered partial triplet subbeams.

Only a unique fully covered two-hand measure whose source written lengths
match the meter is accepted. A shared sustained note must have two real
stems and an unflagged quarter stem. Cached model rhythms are not evidence.
"""
import collections
from fractions import Fraction
import cv2
import numpy as np
from source_subbeams import discover
from shared_up_quarter import read as shared
from sloped_stacks import read as stack,refine
from source_clock import head_ink

def plan(image,beams,notes,byhead,stats,events,decoded_attacks,segmentation):
    gray=cv2.imread(str(image),0);unit=beams['unit'];sub=discover(gray,beams);decoded={h['head_id']:(a,h)for a in decoded_attacks for h in a['heads']};groups={g['id']:g for g in sub['groups']};numbered=[];review=[]
    for digit in sub['digits']:
        group=groups[digit['beam_id']];value=digit['classification']['value'];ids=[h for a in group['attacks']for h in a['head_ids']]
        if value!=3 or len(ids)!=3 or group['attack_count']!=3 or not all(i in decoded for i in ids):continue
        locations={(decoded[i][0]['measure'],decoded[i][0]['staff'],decoded[i][0]['staff_index'])for i in ids}
        if len(locations)!=1:continue
        mi,staff,si=next(iter(locations));numbered.append({'measure':mi,'staff':staff,'staff_index':si,'head_ids':ids,'parent_beam_id':group['parent_beam_id'],'level':group['physical_beam_count'],'digit_evidence':digit,'actual_rail':{k:group[k]for k in ['slope','intercept','x_start','x_end','sample_support']}})
    proposals=[];beam_index={b['id']:b for b in beams['beams']}
    for mi in sorted({g['measure']for g in numbered}):
        gg=[g for g in numbered if g['measure']==mi]
        if len(gg)<2:continue
        assignment={h:g for g in gg for h in g['head_ids']}
        if len(assignment)!=sum(len(g['head_ids'])for g in gg):continue
        aa=[a for a in decoded_attacks if a['measure']==mi]
        if not aa or any(len(a['heads'])!=1 or a.get('cross_staff_beam')for a in aa)or {a['staff']for a in aa}!={'1','2'}:continue
        if len({a['system_index']for a in aa})!=1:continue
        ee=[e for e in events if e['measure_index']==mi]
        if any(e['rest']for e in ee):continue
        times=[t for t in stats['time_changes']if t['measure_index']<=mi and t['beats']and t['beat_type']]
        if not times:continue
        meter=Fraction(int(times[-1]['beats'])*4,int(times[-1]['beat_type']));timeline=[];ends={};valid=True
        for staff in ['1','2']:
            cursor=Fraction(0)
            for a in sorted((a for a in aa if a['staff']==staff),key=lambda a:a['x']):
                h=a['heads'][0];hi=h['head_id'];group=assignment.get(hi);beam=beam_index[a['beam_id']]
                if h['geometry_residual']>.35 or not head_ink(gray,{'head':segmentation['heads'][hi]},unit)['accepted']:valid=False;break
                if group:
                    rail=group['actual_rail'];level=group['level']
                else:
                    rail=beam;level=a['physical_beam_count']
                actual=stack(gray,a['x'],rail['slope']*a['x']+rail['intercept'],rail['slope'],unit)
                if actual['count']!=level or level not in[1,2,3]:valid=False;break
                sx=a['x'];by=rail['slope']*sx+rail['intercept'];lo,high=sorted([h['center'][1],by]);ya=round(lo+.4*unit);yb=round(high-.4*unit)
                xa=max(0,round(sx-.2*unit));xb=min(gray.shape[1],round(sx+.2*unit)+1)
                path=np.any(gray[max(0,ya):min(gray.shape[0],yb),xa:xb]<200,axis=1)
                if len(path)<unit or float(np.mean(path))<.8:valid=False;break
                duration=Fraction(1,2**level)*(Fraction(2,3)if group else 1)
                timeline.append({'head_id':hi,'staff':staff,'onset':str(cursor),'duration':str(duration),'actual_notes':3 if group else None,'normal_notes':2 if group else None,
                                 'type':{1:'eighth',2:'16th',3:'32nd'}[level],'physical_beam_count':level,'group_id':gg.index(group)if group else None,'actual_stack':actual})
                cursor+=duration
            ends[staff]=str(cursor)
        if not valid or set(ends.values())!={str(meter)}:continue
        sustains=[];identities={};available={e['head_id']:e for e in timeline}
        # Keep baseline note identities accountable. A duplicate pitch at a
        # shared head must be a separately proved sustained physical role.
        for n in [n for n in notes if n['measure']==mi and not n['grace']]:
            assigned=[hi for hi,(mapped,record)in byhead.items()if mapped is n and hi in available]
            if len(assigned)==1:identities[n['token']['token_index']]={'head_id':assigned[0],'role':'main'};continue
            point=n['token']['image_coordinates'];choices=[]
            if point is None:valid=False;break
            for hi,e in available.items():
                a,h=decoded[hi]
                if e['staff']!=n['staff']or abs(h['center'][0]-point[0])>1.7*unit or abs(h['center'][1]-point[1])>4*unit:continue
                if n['step']!=h['step']or int(n['octave'])!=h['octave']:continue
                proof=shared(gray,segmentation['heads'][hi],segmentation['staffs'][a['staff_index']],beam_index[a['beam_id']],unit)
                if proof:choices.append({'head_id':hi,'staff':e['staff'],'onset':e['onset'],'duration':'1','type':'quarter','proof':proof,'source_token_index':n['token']['token_index']})
            if len(choices)!=1 or Fraction(choices[0]['onset'])+1>meter:valid=False;break
            sustains.append(choices[0]);identities[n['token']['token_index']]={'head_id':choices[0]['head_id'],'role':'sustain'}
        if not valid or len({e['head_id']for e in sustains})!=len(sustains):continue
        # Grace notes are retained in source order; their actual small head
        # must be present before the first normal source attack on that hand.
        graces=[]
        for n in [n for n in notes if n['measure']==mi and n['grace']]:
            point=n['token']['image_coordinates'];source=[a for a in aa if a['staff']==n['staff']]
            if point is None or point[0]>=min(a['x']for a in source):valid=False;break
            choices=[(hi,h)for hi,h in enumerate(segmentation['heads'])if abs(h['center'][0]-point[0])<.8*unit and abs(h['center'][1]-point[1])<unit and hi not in available]
            if len(choices)!=1:valid=False;break
            hi,h=choices[0];proof=head_ink(gray,{'head':h},unit)
            if not proof['accepted']:valid=False;break
            graces.append({'source_token_index':n['token']['token_index'],'head_id':hi,'staff':n['staff'],'onset':'0','actual_head':proof})
        if not valid:continue
        proposals.append({'measure':mi,'mode':'partial_source_group_timeline','groups':gg,'timeline':timeline,'sustains':sustains,'graces':graces,
             'baseline_identity_coverage':identities,'meter_quarters':str(meter),'endpoints':ends,'source_numbered_groups':len(gg),
             'model_onsets_used_for_timeline':False,'reference_used':False,'automatic_publication_approved':False})
    return {'proposals':proposals,'review':review,'actual_subbeams':sub,'reference_used':False}
