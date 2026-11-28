"""Remove decoded tuplet scaling only for a complete physical ordinary lane.

Every head in the bounded staff interval must have a single measured stem.
All source heads pointing with the lane are owned exactly once. Written values,
source rails/flags, printed meter and complete bar duration are independent of
the decoder clock. This does not reconstruct incomplete other lanes or pitches.
"""
import collections,copy,hashlib,json,sys,xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from score_mapping import align
from source_temporal_notes import read as temporal
from source_assignment import assign
from repair_octave import written_index
from octave_lines import staff_lines
from ledger_pitch import read as ledger
from source_backbone_values import stem
from source_quantized_clock import value,VALUES
from source_scaled_flags import read as scaled_flag
from source_mixed_lobes import fit
from source_small_clef_context import build as clefs,at
from source_meter_numeric_words import detect as meters
from source_paired_clock import physical_bars,coupled_rails
from tuplet_digits import detect as digits
from source_actual_rests import read as actual_rests,events as rest_events,bind as bind_rests
from source_clock import replay
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
FIELDS=['part','measure','staff','voice','onset','duration','step','alter','octave','grace','chord']
def plan(image,primary,tokens,segmentation,unit,candidate):
    image,primary,tokens,candidate=map(Path,[image,primary,tokens,candidate]);g=cv2.imread(str(image),0);root=ET.parse(primary).getroot();current_root=ET.parse(candidate).getroot();tt=json.loads(tokens.read_text());nn,reject=align(root,tt)
    if reject:return {'proposals':[],'review':[{'reason':'generator_identity_not_exact'}],'reference_used':False}
    if len(root.findall('part'))!=1 or len(current_root.findall('part'))!=1 or len(root.findall('part/measure'))!=len(current_root.findall('part/measure')):return {'proposals':[],'review':[{'reason':'part_or_measure_inventory_changed'}],'reference_used':False}
    try:timed=temporal(root);current=temporal(current_root)
    except ValueError as error:
        if str(error)!='Conflicting simultaneous physical clef events':raise
        return {'proposals':[],'review':[{'reason':'contradictory_timed_clef_context','detail':str(error)}],'reference_used':False}
    if len(nn)!=len(current):return {'proposals':[],'review':[{'reason':'pitched_inventory_changed'}],'reference_used':False}
    for n,t in zip(nn,timed):n['clef']=t['clef']
    signature=lambda n:tuple(n[k]for k in FIELDS)
    by_signature=collections.defaultdict(list)
    for i,n in enumerate(current):by_signature[signature(n)].append(i)
    bindings={i:by_signature[signature(n)][0]for i,n in enumerate(nn)if len(by_signature[signature(n)])==1}
    seg=copy.deepcopy(segmentation);owned,_=assign(nn,seg,[],g,2,{1:0},written_index);context=clefs(g,seg,tt);meter=meters(g,seg);proposals=[];review=[];value_cache={}
    old_rests=rest_events(root);tagged_rests=rest_events(replay(tt,[]));current_rests=rest_events(current_root)
    def physical(hid,si):
        if(hid,si)not in value_cache:
            h=seg['heads'][hid];v=value(g,h,seg['staffs'][si],unit)
            if v is None:
                flags=[p for up in[True,False]if(p:=scaled_flag(g,h,seg['staffs'][si],unit,up))is not None and p['accepted']]
                if len(flags)==1:
                    p=flags[0];v={'type':{1:'eighth',2:'16th',3:'32nd',4:'64th'}[p['level']],'dots':0,'up':p['source_stem']['direction']=='up','stem':p['source_stem'],'beam_level':p['level'],'flag':p}
            if v is not None and v['type']not in ['half','whole']:
                heads=[p for p in fit(g,h,seg['staffs'][si],unit)if p['accepted']and p['kind']=='filled'and np.hypot(*(np.array(p['center'])-h['center']))<.35*unit]
                if len(heads)!=1:v=None
                else:v={**v,'positive_filled_head':heads[0]}
            value_cache[hid,si]=v
        return value_cache[hid,si]
    for mi,m in enumerate(root.findall('part/measure'),1):
        indices=[i for i,n in enumerate(nn)if n['measure']==mi];cm=current_root.findall('part/measure')[mi-1]
        voices=sorted({nn[i]['voice']for i in indices if nn[i]['node'].find('time-modification')is not None})
        for voice in voices:
            ids=[i for i in indices if nn[i]['voice']==voice];reason=None
            if len(ids)<2 or any(nn[i]['grace']or nn[i]['chord']or i not in bindings for i in ids):continue
            if any(c.findtext('voice','1')==voice and c.find('rest')is not None for c in cm.findall('note')):continue
            if any(i not in owned or owned[i]['assignment_ambiguous']or owned[i].get('reading_order_conflict')for i in ids):continue
            sis={owned[i]['staff_index']for i in ids}
            if len(sis)!=1:continue
            si=next(iter(sis));staff=seg['staffs'][si];pair=si//2*2
            if pair+1>=len(seg['staffs']):continue
            selected={owned[i]['head_id']for i in ids}
            if len(selected)!=len(ids):continue
            xmin=min(owned[i]['head']['center'][0]for i in ids);xmax=max(owned[i]['head']['center'][0]for i in ids);bars=physical_bars(g,seg['staffs'][pair],seg['staffs'][pair+1],(xmin+xmax)/2,unit);left=[b for b in bars if b['x']<xmin-.4*unit];right=[b for b in bars if b['x']>xmax+.4*unit]
            if not left or not right or any(xmin+.4*unit<b['x']<xmax-.4*unit for b in bars):continue
            lb,rb=max(left,key=lambda b:b['x']),min(right,key=lambda b:b['x']);rr=[]
            source_rests=actual_rests(g,seg,[pair,pair+1],[lb,rb],unit)
            rest_binding=bind_rests(old_rests[mi],tagged_rests[mi],current_rests[mi],source_rests['rows'],tt,unit)
            if source_rests['uncertain']or rest_binding is None or any(r['current_rest_index']is None or r['source_model_rest']['voice']==voice for r in rest_binding['source_rests']):review.append({'measure':mi,'voice':voice,'reason':'actual_rest_not_uniquely_owned_by_another_retained_voice'});continue
            for i in ids:
                n=nn[i];now=current[bindings[i]];a=owned[i];h=a['head'];x,y=h['center'];cp=at(context,si,x);v=physical(a['head_id'],si);geo=None if cp is None else ledger(h,staff,cp[0],g)
                if v is None or geo is None or geo['residual']>.3 or (n['step'],n['octave'])!=('CDEFGAB'[geo['index']%7],geo['index']//7):reason='source_value_or_pitch_not_proved';break
                if (v['type'],v['dots'])!=(now['node'].findtext('type'),len(now['node'].findall('dot'))):reason='written_value_conflict';break
                if now['node'].find('time-modification')is None and n['node'].find('time-modification')is not None:reason='current_tuplet_already_changed';break
                rr.append({'ordinal':bindings[i],'baseline_ordinal':i,'head_id':a['head_id'],'head':h,'x':x,'staff_index':si,'staff':n['staff'],'value':v,'duration':str(VALUES[v['type']]*(F(3,2)if v['dots']else 1)),'source_note':{k:now[k]for k in FIELDS},'geometry':geo})
            if reason:review.append({'measure':mi,'voice':voice,'reason':reason});continue
            directions={r['value']['up']for r in rr}
            if len(directions)!=1:continue
            up=next(iter(directions));others=[]
            for hid,h in enumerate(seg['heads']):
                x,y=h['center']
                if not lb['x']+.3*unit<x<rb['x']-.3*unit:continue
                nearest=min(range(len(seg['staffs'])),key=lambda k:abs(np.mean(staff_lines(seg['staffs'][k],x))-y));ys=staff_lines(staff,x)
                if nearest!=si or not ys[0]-5*unit<y<ys[-1]+5*unit:continue
                if hid in selected:continue
                stems=[s for d in[True,False]if(s:=stem(g,h,unit,d))is not None]
                if len(stems)!=1 or(stems[0]['direction']=='up')==up:reason='unowned_or_ambiguous_source_stem_in_lane';break
                others.append({'head_id':hid,'opposite_source_stem':stems[0]})
            if reason:review.append({'measure':mi,'voice':voice,'reason':reason});continue
            numeric=[p for p in meter['accepted']if p['staff_index']==si and p['x']<xmin and p['x']<min(q['source_lines'][0][0]for q in staff['points'])+12*unit]
            if len(numeric)!=1:continue
            mp=numeric[0];bar=F(mp['numerator']*4,mp['denominator']);oldtime=[t for mm in current_root.findall('part/measure')[:mi]for t in mm.findall('attributes/time')]
            if not oldtime or F(int(oldtime[-1].findtext('beats'))*4,int(oldtime[-1].findtext('beat-type')))!=bar:continue
            if sum((F(r['duration'])for r in rr),F(0))!=bar:continue
            beams,covered=coupled_rails(g,[r for r in rr if r['value']['beam_level']and not r['value'].get('flag')],unit)
            if covered!={r['ordinal']for r in rr if r['value']['beam_level']and not r['value'].get('flag')}:continue
            groups=[];remaining={r['ordinal']for r in rr if r['value']['beam_level']and not r['value'].get('flag')};lookup={r['ordinal']:r for r in rr};digit_evidence=[]
            while remaining:
                component={min(remaining)}
                while True:
                    expanded=component|{i for b in beams if component&set(b['ordinals'])for i in b['ordinals']}
                    if expanded==component:break
                    component=expanded
                remaining-=component;members=sorted([lookup[i]for i in component],key=lambda r:r['x']);group_proofs=[b for b in beams if set(b['ordinals'])<=component];line=group_proofs[0]['actual_rail'];beam={**line,'id':len(groups),'x_start':members[0]['value']['stem']['x'],'x_end':members[-1]['value']['stem']['x'],'attack_count':len(members),'attacks':[{'stem_x':r['value']['stem']['x'],'head_ids':[r['head_id']],'heads':[{'stem_direction':'up'if up else'down','head_id':r['head_id']}]}for r in members]};dd=digits(g,{'unit':unit,'beams':[beam]});digit_evidence.extend(dd);groups.append({'ordinals':sorted(component),'source_rail_group':beam,'digit_candidates':dd})
            if any(d['classification']['accepted']for d in digit_evidence):review.append({'measure':mi,'voice':voice,'reason':'actual_printed_numeric_tuplet_candidate_requires_separate_proof','candidates':digit_evidence});continue
            cursor=F(0)
            for r in sorted(rr,key=lambda r:r['x']):r['onset']=str(cursor);cursor+=F(r['duration'])
            proposals.append({'measure':mi,'voice':voice,'staff_index':si,'up':up,'rows':rr,'opposite_stem_inventory':others,'source_barlines':[lb,rb],'source_meter':mp,'bar_length':str(bar),'source_beams':beams,'source_full_beam_groups':groups,'complete_source_lane':True,'no_gaps_or_fillers':True,'all_lane_source_heads_owned':True,'reference_used':False})
    return {'proposals':proposals,'review':review,'source_inputs':[{'path':str(p),'sha256':sha(p)}for p in[image,primary,tokens]],'candidate':str(candidate),'candidate_sha256':sha(candidate),'reference_used':False}
