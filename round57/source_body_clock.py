"""Recover source-proved shared chord tones while preserving actual grace nodes.

Every existing pitched node must have a unique actual owner; source-proved
clock, physical staff and pitch corrections are explicit and replay-checked.
All source heads/rests form unique complete staff lanes.
Only a source-proved paired bare quarter or actual shared hollow chord member
can be added. Existing reduced flagged grace nodes keep their original clocks.
"""
import collections,copy,json,sys,xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT.parent/'optimal-omr/scripts')]
from source_staff_grid_prefix import extend
from source_body_inventory_v3 import read as inventory
from source_chord_partition import partition
from source_stem_chord_clock import numeric_groups
from source_beam_digit_exclusion import read as exclude_digits
from score_mapping import align
from source_temporal_notes import read
from source_meter_numeric_words import detect as meters
from source_legacy_header_key import read as header_key
from source_actual_rests import events as rest_events,bind as bind_rests
from source_clock import replay
from source_counterstem_clock import unique_matching
from source_document_ties import sha
from source_structural_sign_exclusion import read as exclude_sign
from normalize_musicxml import key_alter
from source_preserved_grace import read as grace_proof
FIELDS=['part','measure','staff','voice','onset','duration','step','alter','octave','grace','chord']
def identity(n):return {k:n[k]for k in FIELDS}
def complete_lengths(attacks,u):
    totals={s:sum((F(a['duration'])for a in attacks if a['staff']==s),F(0))for s in ['1','2']};candidates={totals['1']/n for n in range(1,5)}&{totals['2']/n for n in range(1,5)};accepted=[];tested=[]
    for length in sorted(candidates):
        clocks={s:partition([a for a in attacks if a['staff']==s],length,u)for s in ['1','2']};valid=all(len(q)==1 for q in clocks.values());flat=[a for q in clocks.values()if len(q)==1 for lane in q[0]for a in lane]
        if valid and any(abs(a['column_x']-b['column_x'])<.65*u and a['onset']!=b['onset']for a in flat for b in flat):valid=False
        tested.append({'length':str(length),'staff_partition_counts':{s:len(q)for s,q in clocks.items()},'all_source_columns_agree':valid})
        if valid:accepted.append((length,clocks))
    return accepted,{'source_written_duration_totals':{s:str(n)for s,n in totals.items()},'tested_lengths':tested,'all_lane_counts_one_through_four_competed':True,'no_gaps_fillers_or_model_duration_targets':True}
def plan(image,primary,tokens,segmentation,beams,candidate):
    image,primary,tokens,segmentation,beams,candidate=map(Path,[image,primary,tokens,segmentation,beams,candidate]);g=cv2.imread(str(image),0);seg,prefix=extend(g,json.loads(segmentation.read_text()));u=json.loads(beams.read_text())['unit'];tt=json.loads(tokens.read_text());root=ET.parse(primary).getroot();current_root=ET.parse(candidate).getroot();base,reject=align(root,tt);review=[];proposals=[]
    extra_inputs=[]
    def result():return {'proposals':proposals,'review':review,'source_grid_prefix':prefix,'inference_inputs':{k:str(v)for k,v in {'image':image,'primary':primary,'tokens':tokens,'segmentation':segmentation,'beams':beams}.items()},'candidate':str(candidate),'candidate_sha256':sha(candidate),'source_inputs':sorted({r['path']:r for r in [{'path':str(p),'sha256':sha(p)}for p in [image,primary,tokens,segmentation,beams]]+extra_inputs}.values(),key=lambda r:r['path']),'reference_used':False}
    if reject or len(root.findall('part'))!=1 or len(current_root.findall('part'))!=1 or len(root.findall('part/measure'))!=len(current_root.findall('part/measure')):review.append({'reason':'exact_single_part_generator_identity_required'});return result()
    try:current=read(current_root)
    except ValueError as e:
        if str(e)!='Conflicting simultaneous physical clef events':raise
        review.append({'reason':'contradictory_timed_clef_context'});return result()
    source=inventory(g,seg,tt,u);meter=meters(g,seg);original_rests=rest_events(root);tagged_rests=rest_events(replay(tt,[]));now_rests=rest_events(current_root)
    for c in source['candidates']:
        bounds=[b['x']for b in c['barlines']]
        if c['issues']:review.append({'bars':bounds,'reason':'incomplete_source_inventory','details':c['issues']});continue
        rows=copy.deepcopy(c['rows']);lookup={r['id']:r for r in rows};lb,rb=c['barlines'];sis=c['staff_indices'];models=[]
        for i,n in enumerate(base):
            point=n['token'].get('image_coordinates')
            if point is None or not lb['x']<point[0]<rb['x']:continue
            options=[si for si in range(len(seg['staffs']))if si%2==int(n['staff'])-1];near=min(options,key=lambda si:abs(np.mean([p[1]for p in seg['staffs'][si]['points'][0]['source_lines']])-point[1]))
            if near in sis:models.append((i,n))
        measures={n['measure']for i,n in models}
        if len(measures)!=1:continue
        mi=next(iter(measures));whole=[(i,n)for i,n in enumerate(base)if n['measure']==mi];now=[(i,n)for i,n in enumerate(current)if n['measure']==mi]
        if any(n.get('alignment')!='verified_generator_replay'for i,n in models):review.append({'measure':mi,'reason':'verified_generator_replay_required'});continue
        if {i for i,n in whole}!={i for i,n in models}or len(rows)<len(now)or len(now)!=len(models):continue
        # Baseline/source attention identities remain exact within the retained
        # voice sequences; other modified measures do not invalidate this one.
        binding={};valid=True
        for staff,voice in {(n['staff'],n['voice'])for i,n in models}:
            aa=[(i,n)for i,n in models if(n['staff'],n['voice'])==(staff,voice)];bb=[(i,n)for i,n in now if(n['staff'],n['voice'])==(staff,voice)];signature=lambda n:(n['step'],n['alter'],n['octave'],n['grace'],n['node'].findtext('type'),len(n['node'].findall('dot')))
            if len(aa)!=len(bb)or [signature(n)for i,n in aa]!=[signature(n)for i,n in bb]:valid=False;break
            binding.update({i:j for(i,n),(j,m)in zip(aa,bb)})
        if not valid or len(binding)!=len(now):continue
        grace_rows=[];grace_ids=set();grace_anchors=set()
        for i,n in models:
            if not n['grace']:continue
            current_index=binding[i];retained=current[current_index]
            if identity(n)!=identity(retained)or any(nn['node'].find(tag)is not None for nn in [n,retained]for tag in ['chord','time-modification','tie','notations/tied','dot']):valid=False;break
            candidates=[r for r in rows if r['staff']==n['staff']and(r['step'],r['octave'])==(n['step'],n['octave'])and abs(r['x']-n['token']['image_coordinates'][0])<1.5*u and abs(r['head']['center'][1]-n['token']['image_coordinates'][1])<u and not r.get('adjacent_pair')]
            proven=[]
            for r in candidates:
                proof=grace_proof(g,r['head'],seg['staffs'][r['staff_index']],u)
                if proof and proof['written_type']==n['node'].findtext('type'):proven.append((r,proof))
            if len(proven)!=1:valid=False;break
            r,proof=proven[0];attacks=[a for a in c['attacks']if r['id']in a['heads']]
            if len(attacks)!=1 or attacks[0]['heads']!=[r['id']]or any(k in b['ordinals']for k,rr in enumerate(rows)if rr['id']==r['id']for b in c['source_rails']):valid=False;break
            following=[(j,nn)for j,nn in models if j>i and not nn['grace']and(nn['staff'],nn['voice'])==(n['staff'],n['voice'])]
            if not following:valid=False;break
            anchor_i,anchor=following[0]
            if anchor_i in grace_anchors:valid=False;break
            grace_anchors.add(anchor_i);grace_ids.add(r['id']);grace_rows.append({'id':r['id'],'ordinal':current_index,'baseline_ordinal':i,'anchor_baseline_ordinal':anchor_i,'source_note':identity(retained),'source_token':n['token'],'head':r['head'],'geometry':r['geometry'],'source_grace_proof':proof})
        if not valid:review.append({'measure':mi,'reason':'existing_grace_source_or_anchor_unproved'});continue
        c=copy.deepcopy(c);c['attacks']=[a for a in c['attacks']if not set(a['heads'])&grace_ids];models=[(i,n)for i,n in models if not n['grace']];now=[(i,n)for i,n in now if not n['grace']];old_rows=rows;rows=[r for r in rows if r['id']not in grace_ids];lookup={r['id']:r for r in rows};new_indices={r['id']:i for i,r in enumerate(rows)}
        for rail in c['source_rails']:rail['ordinals']=[new_indices[old_rows[i]['id']]for i in rail['ordinals']]
        mm=[]
        for si in sis:
            eligible=[m for m in meter['accepted']if m['staff_index']==si and m['x']<lb['x']]
            if len(eligible)!=1:break
            mm.append(eligible[0])
        inherited=False;lengths,length_proof=complete_lengths(c['attacks'],u)
        if len(lengths)!=1:review.append({'measure':mi,'reason':'source_complete_bar_length_not_unique','proof':length_proof});continue
        length,clocks=lengths[0]
        if mm and(len(mm)!=2 or len({(m['numerator'],m['denominator'])for m in mm})!=1 or F(mm[0]['numerator']*4,mm[0]['denominator'])!=length):continue
        times=[t for m in current_root.findall('part/measure')[:mi]for t in m.findall('attributes/time')]
        if not times or times[-1].find('senza-misura')is not None or not times[-1].findtext('beats','').isdigit()or F(int(times[-1].findtext('beats'))*4,int(times[-1].findtext('beat-type')))!=length:continue
        streams=[{'staff':s,'attacks':aa}for s,q in clocks.items()for aa in q[0]];all_attacks=[a for s in streams for a in s['attacks']]
        if any(abs(a['column_x']-b['column_x'])<.65*u and a['onset']!=b['onset']for a in all_attacks for b in all_attacks):continue
        groups=numeric_groups(g,rows,c['source_rails'],u)
        if any(d['classification']['accepted']for q in groups for d in q['digit_candidates']):review.append({'measure':mi,'reason':'printed_tuplet_candidate_requires_separate_proof'});continue
        for group in groups:
            group['supported_digit_exclusion']=exclude_digits(g,group['source_rail_group'],u)
        if any(not q['supported_digit_exclusion']['excluded']for q in groups):review.append({'measure':mi,'reason':'supported_beam_side_numeral_not_excluded','groups':groups});continue
        options={i:[r['id']for r in rows if(r['step'],r['octave'])==(n['step'],n['octave'])and(r['value']['type'],r['value']['dots'])==(n['node'].findtext('type'),len(n['node'].findall('dot')))and abs(r['x']-n['token']['image_coordinates'][0])<2*u and abs(r['head']['center'][1]-n['token']['image_coordinates'][1])<6*u]for i,n in models};active={i:hh for i,hh in options.items()if hh};owned=unique_matching(active)
        if owned is None:continue
        residual=[i for i,n in models if i not in owned];remaining=[r for r in rows if r['id']not in owned.values()]
        if len(residual)>1:continue
        if residual:
            i=residual[0];n=base[i];point=n['token']['image_coordinates'];possible=[r for r in remaining if r['staff']==n['staff']and(r['value']['type'],r['value']['dots'])==(n['node'].findtext('type'),len(n['node'].findall('dot')))and abs(r['x']-point[0])<2*u and abs(r['head']['center'][1]-point[1])<6*u]
            if len(possible)!=1 or n['node'].find('tie')is not None or n['node'].find('notations/tied')is not None:continue
            owned[i]=possible[0]['id']
        if len(owned)!=len(models):continue
        for i,hid in owned.items():lookup[hid].update(ordinal=binding[i],baseline_ordinal=i,source_note=identity(current[binding[i]]),source_token=base[i]['token'],new_pitch=[lookup[hid]['step'],current[binding[i]]['alter'],lookup[hid]['octave']])
        missing=[r for r in rows if 'ordinal'not in r]
        for r in missing:
            body=r.get('split_body');pair=r.get('adjacent_pair')
            if body is not None and body['kind']=='filled'and r['value']['type']=='quarter'and not r['value']['dots']and pair is not None:
                partners=[q for q in rows if q.get('adjacent_pair')==pair and q['shape_proof']['kind']=='whole'and 'ordinal'in q]
                if len(partners)!=1 or(r['step'],r['octave'])!=(partners[0]['step'],partners[0]['octave']):valid=False;break
                r['owned_whole_partner']=partners[0]['id'];r['addition_kind']='paired_bare_quarter'
            else:
                attacks=[a for a in c['attacks']if r['id']in a['heads']]
                if len(attacks)!=1 or len(attacks[0]['heads'])<2 or r['value']['type']!='half'or r.get('split_body'):valid=False;break
                peers=[q for q in rows if q['id']in attacks[0]['heads']and 'ordinal'in q and q['shape_proof']['kind']=='half'and q['staff']==r['staff']]
                if len(peers)!=1:valid=False;break
                ss,ps=r['value']['stem'],peers[0]['value']['stem']
                if ss is None or ps is None or ss['direction']!=ps['direction']or abs(ss['x']-ps['x'])>=.18*u or abs(ss['free_y']-ps['free_y'])>=.2*u:valid=False;break
                r['addition_kind']='actual_shared_hollow_chord_member';r['owned_chord_peer']=peers[0]['id']
        if not valid:continue
        actual_rests=[a['proof']for a in c['attacks']if a['rest']];restbinding=bind_rests(original_rests[mi],tagged_rests[mi],now_rests[mi],actual_rests,tt,u)
        if restbinding is None or restbinding['unmatched_model_rests']or any(r['current_rest_index']is None for r in restbinding['source_rests']):continue
        restby={tuple(r['proof']['box']):r for r in restbinding['source_rests']};usedvoices=set()
        for stream in streams:
            votes=collections.Counter(current[lookup[h]['ordinal']]['voice']for a in stream['attacks']for h in a['heads']if 'ordinal'in lookup[h]);choices=[v for v,n in votes.items()if n==max(votes.values(),default=0)and v not in usedvoices]
            if len(choices)!=1:valid=False;break
            voice=choices[0];stream['voice']=voice;usedvoices.add(voice)
            for a in stream['attacks']:
                a['voice']=voice
                for hid in a['heads']:
                    r=lookup[hid];r.update(onset=a['onset'],voice=voice,attack_id=a['id'])
                    if 'ordinal'in r:
                        n=current[r['ordinal']]
                        if (r['step'],r['octave'])!=(n['step'],n['octave'])and(n['node'].find('tie')is not None or n['node'].find('notations/tied')is not None):valid=False
                        if (r['staff'],r['voice'])!=(n['staff'],n['voice'])and(n['node'].find('tie')is not None or n['node'].find('notations/tied')is not None):valid=False
                if a['rest']:
                    a['binding']=restby[tuple(a['proof']['proof']['box'])];b=a['binding']['source_model_rest']
                    if(b['staff'],b['voice'],b['duration'])!=(a['staff'],voice,a['duration']):valid=False
        if not valid:continue
        for gr in grace_rows:
            anchor=[r for r in rows if r.get('baseline_ordinal')==gr['anchor_baseline_ordinal']]
            if len(anchor)!=1:valid=False;break
            anchor=anchor[0];old=gr['source_note']
            if(anchor['staff'],anchor['voice'],anchor['onset'])!=(old['staff'],old['voice'],old['onset'])or not .6*u<anchor['x']-gr['head']['center'][0]<3*u:valid=False;break
            gr['anchor_id']=anchor['id'];gr['onset']=anchor['onset'];gr['voice']=anchor['voice'];gr['staff']=anchor['staff']
        if not valid:review.append({'measure':mi,'reason':'preserved_grace_anchor_clock_or_position_changed'});continue
        keys=[]
        for si in sis:
            staff=seg['staffs'][si];left=min(pt['source_lines'][0][0]for pt in staff['points']);headers=[q for q in source['clef_context']['by_staff'][si]if q['accepted']and q['source_x']<left+6*u];key=header_key(g,staff,headers[0],seg['heads'],u)if len(headers)==1 else None;values=[int(k.findtext('fifths'))for m in current_root.findall('part/measure')[:mi]for k in m.findall('attributes/key')if k.get('number',str(sis.index(si)+1))==str(sis.index(si)+1)]
            if key is None or not key['accepted']or not values or values[-1]!=key['fifths']:valid=False;break
            keys.append(key)
        if not valid:continue
        changed_pitch=[r for r in rows if 'ordinal'in r and((r['step'],r['octave'])!=(r['source_note']['step'],r['source_note']['octave'])or r['staff']!=r['source_note']['staff'])]
        for r in missing+changed_pitch:
            same=[q for q in rows if q['id']!=r['id']and q['staff']==r['staff']and(q['step'],q['octave'])==(r['step'],r['octave'])and F(q['onset'])<F(r['onset'])]
            if same:valid=False;break
            absent=exclude_sign(g,r['head'],seg['staffs'][r['staff_index']],u,lb['x'])
            if absent is None or not absent['accepted']:valid=False;break
            r['alter']=key_alter(r['step'],keys[int(r['staff'])-1]['fifths']);r['pitch_proof']={'source_key':keys[int(r['staff'])-1],'all_supported_source_signs_excluded':absent,'no_prior_source_same_pitch_attack':True}
            r['new_pitch']=[r['step'],r['alter'],r['octave']]
            if r not in missing:
                n=current[r['ordinal']]
                if r['new_pitch']!=[n[k]for k in ['step','alter','octave']]and(n['node'].find('tie')is not None or n['node'].find('notations/tied')is not None):valid=False;break
                continue
            attack=next(a for a in all_attacks if r['id']in a['heads'])
            if r['addition_kind']=='actual_shared_hollow_chord_member':
                peer=lookup[r['owned_chord_peer']]
                if peer['id']not in attack['heads']or(r['staff'],r['voice'],r['onset'],r['duration'])!=(peer['staff'],peer['voice'],peer['onset'],peer['duration']):valid=False;break
            elif len(attack['heads'])!=1:valid=False;break
            # The missing interval must be uncovered by every current event in
            # this voice. No existing note/rest duration is shortened to fit.
            existing=[q for q in rows if 'ordinal'in q and(q['staff'],q['voice'])==(r['staff'],r['voice'])]+[a for s in streams for a in s['attacks']if a['rest']and(a['staff'],a['voice'])==(r['staff'],r['voice'])]
            if r['addition_kind']=='paired_bare_quarter'and any(F(n['onset'])<F(r['onset'])+F(r['duration'])and F(r['onset'])<F(n['onset'])+F(n['duration'])for n in existing):valid=False;break
            neighboring=[n for n in current if n['staff']==r['staff']and n['voice']==r['voice']and abs(n['measure']-mi)<=1 and(n['step'],n['alter'],n['octave'])==(r['step'],r['alter'],r['octave'])]
            if any(n['node'].find('tie')is not None or n['node'].find('notations/tied')is not None for n in neighboring):valid=False;break
        if not valid:continue
        changed_clock=[r for r in rows if 'ordinal'in r and any(r[k]!=r['source_note'][k]for k in ['staff','voice','onset','duration'])]
        if not missing and not changed_clock and not changed_pitch:continue
        for r in missing:r.update(ordinal=None,source_note=None)
        proposals.append({'measure':mi,'unit':u,'bar_length':str(length),'source_complete_length_proof':length_proof,'source_rows':rows,'source_streams':streams,'missing_ids':[r['id']for r in missing],'source_meters':mm,'source_meter_inherited':inherited,'source_keys':keys,'source_barlines':c['barlines'],'source_rails':c['source_rails'],'source_full_beam_groups':groups,'source_body_pairs':c['paired_body_proofs'],'source_nonhead_exclusions':c['source_nonhead_exclusions'],'preserved_graces':grace_rows,'residual_binding_model_ordinals':residual,'existing_model_note_count_retained':True,'all_physical_heads_and_stem_chords_complete':True,'all_existing_written_values_preserved':True,'all_source_heads_and_rests_owned_in_unique_complete_lanes':True,'reference_used':False})
    return result()
