"""Correct an owned dotted quarter and reflow its existing sequential lane.

Only the independently proved standalone note's written value/duration changes.
Every other note retains its existing duration and every gap retains its
existing length. Complete physical stem membership and pitch/order ownership
are required. This does not certify or reinterpret other beam numeral ratios.
"""
import collections,json,sys,xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'round59'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from score_mapping import align
from source_temporal_notes import read as temporal
from source_assignment import assign
from repair_octave import written_index
from source_competing_staff_shapes import read as shapes
from source_stem_role_values import read as role_values,trace
from source_owned_dot_quarter import read as dotted
from source_lane_stem_inventory import read as stem_inventory
from source_small_clef_context import build as clefs,at
from source_ruler_pitch_v2 import read as pitch
from source_paired_clock import physical_bars
from source_quantized_clock import VALUES
from source_meter_numeric_words import detect as meters
from source_actual_rests import read as source_rests,events as rest_events,bind as bind_rests
from source_clock import replay
from source_document_ties import sha
FIELDS=['part','measure','staff','voice','onset','duration','step','alter','octave','grace','chord']

def plan(image,primary,tokens,segmentation,beam_graph,candidate):
    # Raster caches retain backing arrays for many font sizes/fractional
    # origins across unrelated pages. Scope them to this replay; no computed
    # glyph or recognition verdict is changed by releasing cache entries.
    from source_small_clef_context import templates as clef_templates
    from source_fast_flags import glyphs as flag_glyphs
    clef_templates.cache_clear();flag_glyphs.cache_clear()
    try:
        return _plan(image,primary,tokens,segmentation,beam_graph,candidate)
    finally:
        clef_templates.cache_clear();flag_glyphs.cache_clear()

def _plan(image,primary,tokens,segmentation,beam_graph,candidate):
    paths={k:Path(v).resolve()for k,v in dict(image=image,primary=primary,tokens=tokens,segmentation=segmentation,beam_graph=beam_graph).items()}
    candidate=Path(candidate).resolve();proposals=[];review=[]
    result=lambda:{'proposals':proposals,'review':review,'inference_inputs':{k:str(v)for k,v in paths.items()},
                   'source_inputs':[{'path':str(p),'sha256':sha(p)}for p in paths.values()],
                   'candidate':str(candidate),'candidate_sha256':sha(candidate),'reference_used':False}
    gray=cv2.imread(str(paths['image']),0);seg=json.loads(paths['segmentation'].read_text());u=json.loads(paths['beam_graph'].read_text())['unit'];tt=json.loads(paths['tokens'].read_text())
    root=ET.parse(paths['primary']).getroot();nowroot=ET.parse(candidate).getroot()
    if len(root.findall('part'))!=1 or len(nowroot.findall('part'))!=1 or len(root.findall('part/measure'))!=len(nowroot.findall('part/measure')):return result()
    base,rejected=align(root,tt)
    if rejected:return result()
    try:old=temporal(root);now=temporal(nowroot)
    except ValueError:return result()
    for n,t in zip(base,old):n['clef']=t['clef']
    owned,_=assign(base,seg,[],gray,2,{1:0},written_index)
    contexts=clefs(gray,seg,tt)
    base_rests,tagged_rests,current_rests=rest_events(root),rest_events(replay(tt,[])),rest_events(nowroot)
    cache={}
    for mi in range(1,len(root.findall('part/measure'))+1):
        voices=sorted({n['voice']for n in base if n['measure']==mi})
        for voice in voices:
            aa=[(i,n)for i,n in enumerate(base)if n['measure']==mi and n['voice']==voice]
            bb=[(i,n)for i,n in enumerate(now)if n['measure']==mi and n['voice']==voice]
            sig=lambda n:(n['staff'],n['step'],n['alter'],n['octave'],n['grace'],n['chord'])
            if len(aa)<2 or len(aa)!=len(bb)or [sig(n)for i,n in aa]!=[sig(n)for i,n in bb]:continue
            if any(n['grace']or n['chord']for i,n in bb):continue
            if any(r['voice']==voice for r in current_rests[mi]):continue
            if any(i not in owned or owned[i]['assignment_ambiguous']or owned[i].get('reading_order_conflict')for i,n in aa):continue
            sis={owned[i]['staff_index']for i,n in aa}
            if len(sis)!=1 or len({owned[i]['head_id']for i,n in aa})!=len(aa):continue
            si=next(iter(sis));staff=seg['staffs'][si];pair=si//2*2
            if pair+1>=len(seg['staffs']):continue
            rows=[];valid=True;has_owned_dot_correction=False
            for (i,n),(j,q)in zip(aa,bb):
                a=owned[i];h=a['head'];key=(a['head_id'],si)
                if key not in cache:
                    pp=[p for p in shapes(gray,h,staff,u)if p['accepted']and np.hypot(*(np.array(p['center'])-h['center']))<.35*u]
                    vv=role_values(gray,h,staff,u)if len(pp)==1 and pp[0]['kind']=='filled'else []
                    dp=dotted(gray,h,staff,u)if len(vv)==1 and vv[0]['type']is None else None
                    if dp:vv=[dp]
                    cp=at(contexts,si,h['center'][0]);geo=None if cp is None or len(pp)!=1 else pitch(gray,h,staff,cp[0],u,pp[0])
                    cache[key]=(pp,vv,geo,dp is not None)
                pp,vv,geo,is_dot=cache[key]
                if len(pp)!=1 or pp[0]['kind']!='filled'or len(vv)!=1 or vv[0]['type']is None or geo is None or geo['index']!=n['octave']*7+'CDEFGAB'.index(n['step']):valid=False;break
                v=vv[0]
                if (v['type'],v['dots'])!=(q['node'].findtext('type'),len(q['node'].findall('dot'))):
                    if not is_dot or q['node'].find('time-modification')is not None or q['node'].find('beam')is not None:valid=False;break
                    has_owned_dot_correction=True
                rows.append({'id':f'h{a["head_id"]}','ordinal':j,'baseline_ordinal':i,'head_id':a['head_id'],'head':h,
                             'x':h['center'][0],'staff_index':si,'staff':n['staff'],'shape_proof':pp[0],
                             'geometry':geo,'value':v,'source_note':{k:q[k]for k in FIELDS},
                             'source_token':n['token'],'owned_dot_reader':is_dot})
            if not valid or not has_owned_dot_correction:continue
            directions={r['value']['up']for r in rows}
            if len(directions)!=1:continue
            rows.sort(key=lambda r:r['x']);xmin,xmax=rows[0]['x'],rows[-1]['x'];bars=physical_bars(gray,seg['staffs'][pair],seg['staffs'][pair+1],(xmin+xmax)/2,u)
            left=[b for b in bars if b['x']<xmin-.4*u];right=[b for b in bars if b['x']>xmax+.4*u]
            if not left or not right or any(xmin+.4*u<b['x']<xmax-.4*u for b in bars):continue
            lb,rb=max(left,key=lambda b:b['x']),min(right,key=lambda b:b['x'])
            inventory=stem_inventory(gray,staff,[lb['x'],rb['x']],u,rows,next(iter(directions)))
            if not inventory['all_actual_selected_direction_stems_owned']:review.append({'measure':mi,'voice':voice,'reason':'actual_stem_inventory_incomplete','inventory':inventory});continue
            rests=source_rests(gray,seg,[pair,pair+1],[lb,rb],u)
            rbinding=bind_rests(base_rests[mi],tagged_rests[mi],current_rests[mi],rests['rows'],tt,u)
            if rests['uncertain']or rbinding is None or any(r['current_rest_index']is None or r['source_model_rest']['voice']==voice for r in rbinding['source_rests']):review.append({'measure':mi,'voice':voice,'reason':'source_rests_not_independently_owned','uncertain':rests['uncertain']});continue
            rails,issues=trace(gray,rows,u)
            if issues:review.append({'measure':mi,'voice':voice,'reason':'physical_rails_incomplete','issues':issues});continue
            if [r['ordinal']for r in rows]!=[j for j,q in bb]:continue
            delta=F(0);previous_end=F(0)
            for r in rows:
                old_onset,old_duration=F(r['source_note']['onset']),F(r['source_note']['duration'])
                gap=old_onset-previous_end
                if gap<0:valid=False;break
                q=now[r['ordinal']]['node'];changed=(r['value']['type'],r['value']['dots'])!=(q.findtext('type'),len(q.findall('dot')))
                duration=VALUES[r['value']['type']]*(F(3,2)if r['value']['dots']else 1)if changed else old_duration
                r.update(onset=str(old_onset+delta),duration=str(duration),old_gap=str(gap),written_value_changed=changed)
                delta+=duration-old_duration;previous_end=old_onset+old_duration
            if not valid or F(rows[0]['source_note']['onset'])!=0:continue
            proposals.append({'measure':mi,'voice':voice,'staff_index':si,'unit':u,'rows':rows,'duration_delta':str(delta),
                              'only_source_owned_standalone_dotted_quarter_duration_changed':True,
                              'existing_other_note_durations_ratios_and_gaps_preserved':True,
                              'source_barlines':[lb,rb],'source_stem_inventory':inventory,'source_rails':rails,
                              'source_rest_ownership':rbinding,
                              'physical_lane_inventory_proved':True,'other_beam_tuplet_meaning_not_certified':True,
                              'reference_targets_or_fixed_cadenza_duration_used':False})
    return result()
