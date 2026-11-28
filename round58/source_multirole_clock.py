"""Source complete principal clocks anchor partial and cross-staff stem roles.

Reference files and old model clock values never schedule an attack. Two
independent full source principal streams establish the written bar length.
Other voices begin at an independently simultaneous column or actual rest,
then use their actual printed values, preserving genuine empty tails.
"""
import collections,copy,itertools,json,sys,xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_role_inventory import read as inventory
from source_staff_grid_prefix import extend
from source_temporal_notes import read
from source_actual_rests import events as rest_events,FIELDS as REST_FIELDS
from source_counterstem_clock import unique_matching
from source_document_ties import sha
from score_mapping import align
from source_stem_chord_clock import numeric_groups
from source_owned_beam_numerals import read as exclude_digits
from source_owned_beam_numerals import actual_signs
from tuplet_digits import detect as digit_detect
FIELDS=['part','measure','staff','voice','onset','duration','step','alter','octave','grace','chord']
def identity(n):return{k:n[k]for k in FIELDS}

def clocks(c,rows,rest_bindings,u):
    lookup={r['id']:r for r in rows};cross=[b for b in c['source_rails']if len({lookup[h]['staff_index']for h in b['source_role_ids']})>1];cross_ids={h for b in cross for h in b['source_role_ids']};anchors=[]
    # Both opposing principal streams on the same physical staff must be
    # independently complete and agree on all simultaneous source columns.
    for staff in ['1','2']:
        candidate=[]
        for direction in ['up','down']:
            aa=[a for a in c['attacks']if a['heads']and all(lookup[h]['staff']==staff and lookup[h]['value']['stem']and lookup[h]['value']['stem']['direction']==direction and h not in cross_ids for h in a['heads'])]
            aa.sort(key=lambda a:a['column_x'])
            if not aa:break
            votes=collections.Counter(lookup[h]['source_note']['voice']for a in aa for h in a['heads']if lookup[h].get('source_note'))
            if not votes:break
            top=max(votes.values());vv=[v for v,n in votes.items()if n==top]
            if len(vv)!=1:break
            cursor=F(0);out=[]
            for a in aa:out.append({**a,'onset':str(cursor),'voice':vv[0]});cursor+=F(a['duration'])
            candidate.append({'staff':staff,'voice':vv[0],'attacks':out,'length':cursor,'direction':direction})
        if len(candidate)!=2 or candidate[0]['length']!=candidate[1]['length']or candidate[0]['voice']==candidate[1]['voice']:continue
        first_source_column=min(a['column_x']for a in c['attacks'])
        if any(abs(q['attacks'][0]['column_x']-first_source_column)>.65*u for q in candidate):continue
        if abs(candidate[0]['attacks'][0]['column_x']-candidate[1]['attacks'][0]['column_x'])>.65*u:continue
        fixed=[a for q in candidate for a in q['attacks']]
        if any(abs(a['column_x']-b['column_x'])<.65*u and a['onset']!=b['onset']for a,b in itertools.combinations(fixed,2)):continue
        anchors+=candidate
    if len(anchors)!=2:return [],{'reason':'exactly_two_complete_principal_streams_required','found':len(anchors)}
    length=anchors[0]['length'];fixed={h:a for q in anchors for a in q['attacks']for h in a['heads']};basevoices={r['id']:r['source_note']['voice']for r in rows if r.get('source_note')}
    for h,a in fixed.items():basevoices[h]=a['voice']
    used={r['source_note']['voice']for r in rows if r.get('source_note')};nextvoice=max([int(v)for v in used if v.isdigit()]or[0])+1
    for r in rows:
        if r['id']in basevoices:continue
        if r['id']in fixed:basevoices[r['id']]=fixed[r['id']]['voice'];continue
        if r.get('mixed_pair')and r['shape_proof']['kind']=='half':basevoices[r['id']]=str(nextvoice);nextvoice+=1
        else:return [],{'reason':'unowned_role_has_no_independent_principal_or_split_hollow_lane','head':r['id']}
    choices=[]
    for b in cross:
        vv=sorted({basevoices[h]for h in b['source_role_ids']})
        if not vv:return [],{'reason':'cross_staff_group_no_existing_logical_voice'}
        choices.append(vv)
    solutions=[]
    for assignment in itertools.product(*choices):
        voices=dict(basevoices)
        for b,v in zip(cross,assignment):
            for h in b['source_role_ids']:voices[h]=v
        grouped=collections.defaultdict(list);valid=True
        for a in c['attacks']:
            if a['rest']:continue
            vv={voices[h]for h in a['heads']}
            if len(vv)!=1:valid=False;break
            grouped[next(iter(vv))].append(copy.deepcopy(a))
        if not valid:continue
        streams=[];known=[a for q in anchors for a in q['attacks']]
        # Start existing voices at actual retained rests; new partial lanes
        # must instead take an independently proved simultaneous source column.
        for v,aa in sorted(grouped.items(),key=lambda q:int(q[0])):
            aa.sort(key=lambda a:a['column_x']);rr=[r for r in rest_bindings if r['voice']==v]
            if len(rr)>1 or rr and F(rr[0]['onset'])!=0:valid=False;break
            if rr:
                rest=rr[0];cursor=F(rest['duration']);items=[{'id':f'rest-{rest["index"]}','staff':rest['staff'],'voice':v,'heads':[],'rest':True,'onset':'0','duration':rest['duration'],'type':rest['type'],'dots':rest['dots'],'binding':rest,'column_x':rest['source_rest_proof']['x'],'x':rest['source_rest_proof']['x']}]
            else:
                fixed_starts={F(fixed[h]['onset'])for h in aa[0]['heads']if h in fixed}
                if fixed_starts:starts=fixed_starts
                else:starts={F(k['onset'])for k in known if abs(k['column_x']-aa[0]['column_x'])<.65*u}
                if len(starts)!=1:valid=False;break
                cursor=next(iter(starts));items=[]
            for a in aa:
                if any(h in fixed and F(fixed[h]['onset'])!=cursor for h in a['heads']):valid=False;break
                a.update(onset=str(cursor),voice=v);items.append(a);cursor+=F(a['duration'])
            if not valid or cursor>length:valid=False;break
            streams.append({'voice':v,'staff':items[0]['staff'],'attacks':items,'end':str(cursor),'empty_tail':str(length-cursor)})
            known += [a for a in items if not a['rest']]
        if not valid:continue
        flat=[a for s in streams for a in s['attacks']if not a['rest']];byhead={h:a for a in flat for h in a['heads']}
        if any(abs(a['column_x']-b['column_x'])<.65*u and a['onset']!=b['onset']for a,b in itertools.combinations(flat,2)):continue
        for b in c['source_rails']:
            aa=sorted({byhead[h]['id']:byhead[h]for h in b['source_role_ids']}.values(),key=lambda a:a['column_x'])
            if len({a['voice']for a in aa})!=1 or any(F(a['onset'])+F(a['duration'])!=F(bb['onset'])for a,bb in zip(aa,aa[1:])):valid=False;break
        if not valid:continue
        signature=sorted((h,a['voice'],a['onset'])for h,a in byhead.items())
        if not any(q[0]==signature for q in solutions):solutions.append((signature,streams))
    return [s for _,s in solutions],{'source_bar_length':str(length),'two_complete_principal_streams':[{**q,'length':str(q['length'])}for q in anchors],'cross_staff_voice_assignments_tested':len(list(itertools.product(*choices))),'solution_count':len(solutions),'model_onsets_not_used_to_schedule_notes':True}

def plan(image,primary,tokens,segmentation,beams,candidate):
    image,primary,tokens,segmentation,beams,candidate=map(Path,[image,primary,tokens,segmentation,beams,candidate]);g=cv2.imread(str(image),0);seg,prefix=extend(g,json.loads(segmentation.read_text()));u=json.loads(beams.read_text())['unit'];tt=json.loads(tokens.read_text());root=ET.parse(primary).getroot();nowroot=ET.parse(candidate).getroot();base,reject=align(root,tt);review=[];proposals=[]
    def result():return {'proposals':proposals,'review':review,'inference_inputs':{k:str(p)for k,p in {'image':image,'primary':primary,'tokens':tokens,'segmentation':segmentation,'beams':beams}.items()},'candidate':str(candidate),'candidate_sha256':sha(candidate),'source_inputs':[{'path':str(p),'sha256':sha(p)}for p in [image,primary,tokens,segmentation,beams]],'reference_used':False}
    if reject or len(root.findall('part'))!=1 or len(nowroot.findall('part'))!=1:return result()
    try:now=read(nowroot)
    except ValueError as e:
        if str(e)!='Conflicting simultaneous physical clef events':raise
        return result()
    oldrests=rest_events(nowroot);data=inventory(g,seg,tt,u)
    for c in data['candidates']:
        if not c.get('mixed_body_proofs')or not any(r.get('two_actual_stem_roles')for r in c['rows']):continue
        lb,rb=c['barlines'];sis=c['staff_indices'];models=[]
        for i,n in enumerate(base):
            point=n['token'].get('image_coordinates')
            if point is None or not lb['x']<point[0]<rb['x']:continue
            opts=[j for j in range(len(seg['staffs']))if j%2==int(n['staff'])-1];near=min(opts,key=lambda si:abs(np.mean([p[1]for p in seg['staffs'][si]['points'][0]['source_lines']])-point[1]))
            if near in sis:models.append((i,n))
        mm={n['measure']for i,n in models}
        if len(mm)!=1:continue
        mi=next(iter(mm));current=[(i,n)for i,n in enumerate(now)if n['measure']==mi]
        if c['issues']:review.append({'measure':mi,'reason':'source_role_inventory_incomplete','details':c['issues']});continue
        if len(models)!=len(current)or any(n['grace']or n['node'].find('time-modification')is not None for i,n in current):continue
        binding={};valid=True
        for staff,voice in {(n['staff'],n['voice'])for i,n in models}:
            aa=[(i,n)for i,n in models if(n['staff'],n['voice'])==(staff,voice)];bb=[(i,n)for i,n in current if(n['staff'],n['voice'])==(staff,voice)];sig=lambda n:(n['step'],n['alter'],n['octave'],n['node'].findtext('type'),len(n['node'].findall('dot')))
            if len(aa)!=len(bb)or[sig(n)for i,n in aa]!=[sig(n)for i,n in bb]:valid=False;break
            binding.update({i:j for(i,n),(j,m)in zip(aa,bb)})
        if not valid or len(binding)!=len(current):continue
        rows=copy.deepcopy(c['rows']);lookup={r['id']:r for r in rows}
        options={i:[r['id']for r in rows if(r['step'],r['octave'],r['staff'])==(n['step'],n['octave'],n['staff'])and(r['value']['type'],r['value']['dots'])==(n['node'].findtext('type'),len(n['node'].findall('dot')))and(not r.get('two_actual_stem_roles')or n['node'].findtext('stem')is None or r['value']['stem']['direction']==n['node'].findtext('stem'))and abs(r['x']-n['token']['image_coordinates'][0])<2*u and abs(r['head']['center'][1]-n['token']['image_coordinates'][1])<6*u]for i,n in models};owned=unique_matching(options)
        if owned is None:review.append({'measure':mi,'reason':'exact_typed_stem_role_ownership_not_unique','options':options});continue
        for i,hid in owned.items():r=lookup[hid];n=now[binding[i]];r.update(ordinal=binding[i],baseline_ordinal=i,source_note=identity(n),source_token=base[i]['token'],new_pitch=[n['step'],n['alter'],n['octave']])
        missing=[r for r in rows if 'ordinal'not in r]
        for r in missing:
            if r.get('two_actual_stem_roles'):
                peers=[q for q in rows if q['id']!=r['id']and q.get('physical_body_id')==r['physical_body_id']and 'ordinal'in q]
                kind='same_actual_body_other_stem'
            elif r.get('mixed_pair')and r['shape_proof']['kind']=='half':
                peers=[q for q in rows if q.get('mixed_pair')==r['mixed_pair']and q['shape_proof']['kind']=='filled'and(q['step'],q['octave'])==(r['step'],r['octave'])and 'ordinal'in q]
                kind='separate_same_pitch_hollow_body'
            else:peers=[];kind=None
            if len(peers)!=1:valid=False;break
            peer=peers[0];r.update(addition_kind=kind,owned_peer=peer['id'],new_pitch=[r['step'],peer['new_pitch'][1],r['octave']],ordinal=None,source_note=None,pitch_proof={'same_source_pitch_and_simultaneous_body_peer':peer['id'],'independent_source_ruler_index':r['geometry']['index'],'existing_peer_pitch_retained_without_new_accidental':True})
        if not valid:continue
        bindings=[];actualrest=[a for a in c['attacks']if a['rest']]
        for rest in oldrests[mi]:
            source=[a for a in actualrest if(a['staff'],a['duration'],a['type'],a['dots'])==(rest['staff'],rest['duration'],rest['type'],rest['dots'])and abs(a['column_x']-min(r['x']for r in rows))<.65*u]
            if len(source)!=1 or F(rest['onset'])!=0 or rest['grace']:valid=False;break
            bindings.append({k:rest[k]for k in REST_FIELDS}|{'index':rest['index'],'source_rest_proof':source[0]['proof']})
        if not valid or any(not any(b['source_rest_proof']==a['proof']for b in bindings)for a in actualrest):continue
        solutions,proof=clocks(c,rows,bindings,u)
        if len(solutions)!=1:review.append({'measure':mi,'reason':'source_principal_partial_clock_not_unique','proof':proof});continue
        streams=solutions[0];length=F(proof['source_bar_length']);times=[t for m in nowroot.findall('part/measure')[:mi]for t in m.findall('attributes/time')]
        if not times or times[-1].find('senza-misura')is not None or not times[-1].findtext('beats','').isdigit()or F(int(times[-1].findtext('beats'))*4,int(times[-1].findtext('beat-type')))!=length:continue
        for s in streams:
            for a in s['attacks']:
                for h in a['heads']:lookup[h].update(onset=a['onset'],voice=a['voice'],attack_id=a['id'])
        for r in rows:
            if r['source_note']and(r['staff'],r['voice'])!=(r['source_note']['staff'],r['source_note']['voice']):
                n=now[r['ordinal']]['node']
                if n.find('tie')is not None or n.find('notations/tied')is not None:valid=False;break
        if not valid:continue
        groups=[];sign_ownership=actual_signs(g,rows,u)
        for b in c['source_rails']:
            directions={lookup[h]['value']['stem']['direction']for h in b['source_role_ids']}if len({lookup[h]['staff_index']for h in b['source_role_ids']})==1 else{'up','down'}
            bb={**b['actual_rail'],'id':len(groups),'attack_count':len(b['source_role_ids']),'attacks':[{'heads':[{'stem_direction':d}]}for d in directions]}
            for d in sorted(directions):
                beam={**bb,'attacks':[{'heads':[{'stem_direction':d}]}for _ in b['source_role_ids']]};numeric=digit_detect(g,{'unit':u,'beams':[beam]});exclusion=exclude_digits(g,beam,u,rows,sign_ownership)
                groups.append({'source_rail_role_ids':b['source_role_ids'],'side':d,'digit_candidates':numeric,'supported_digit_exclusion':exclusion})
                if any(q['classification']['accepted']for q in numeric)or not exclusion['excluded']:valid=False;break
        if not valid:review.append({'measure':mi,'reason':'possible_printed_numeral_requires_separate_proof','groups':groups});continue
        for s in streams:
            for a in s['attacks']:
                if a['rest']:
                    b=a['binding'];a['binding']={'current_rest_index':b['index'],'source_model_rest':{k:b[k]for k in REST_FIELDS},'proof':b['source_rest_proof']['proof']}
        proposals.append({'preserved_graces':[],'source_meters':[],'existing_model_note_count_retained':True,'all_physical_heads_and_stem_chords_complete':True,'measure':mi,'unit':u,'bar_length':str(length),'source_rows':rows,'source_streams':streams,'source_rails':c['source_rails'],'source_full_beam_groups':groups,'source_barlines':c['barlines'],'source_principal_clock_proof':proof,'source_nonhead_exclusions':c['source_nonhead_exclusions'],'source_mixed_body_proofs':c['mixed_body_proofs'],'missing_ids':[r['id']for r in missing],'all_existing_pitched_nodes_retained':True,'no_reference_clock_targets':True})
    return result()
