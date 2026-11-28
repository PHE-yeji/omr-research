"""Complete beamed-bar schedules from source ink and emitted-symbol identity.

Ordinary unmarked beam values are checked against the existing exported meter;
absence of an unrecognized tuplet/meter change is not certified. This is an
experimental source-supported clock layer, never full-score acceptance.
"""
import copy
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path

import cv2
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'round73'),str(ROOT/'rhythm'),str(ROOT/'scripts'),
              str(ROOT.parent/'optimal-omr/scripts')]
from copisteria_replay import reading
from copisteria import write
from beam_graph import detect,runs
from source_clock import head_ink
from source_backbone_values import stem
from source_alternating_clock import source_dots
from source_stem_contacts import refine
from octave_lines import staff_lines
from xml_events import analyze

load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def local_graph(gray,seg,indices,bounds):
    xa,ya,xb,yb=bounds
    local={'staffs':[],'heads':[]};ids=[]
    for si in indices:
        st=copy.deepcopy(seg['staffs'][si])
        for p in st['points']:
            p['source_lines']=[[x-xa,y-ya]for x,y in p['source_lines']]
        local['staffs'].append(st)
    for hi,h in enumerate(seg['heads']):
        x,y=h['center']
        if not xa<x<xb or not ya<y<yb:continue
        nearest=min(range(len(seg['staffs'])),key=lambda i:abs(np.mean(staff_lines(seg['staffs'][i],x))-y))
        if nearest not in indices:continue
        local['heads'].append({**h,'center':[x-xa,y-ya]});ids.append(hi)
    image=gray[ya:yb,xa:xb]
    graph=detect(image,local);proofs=[]
    for beam in graph['beams']:
        if beam['attack_count']<2 or any(len(a['head_ids'])!=1 for a in beam['attacks']):continue
        p=refine(image,beam,graph['unit'])
        if p is None:continue
        byhead={ids[h]:j for j,a in enumerate(p['beam']['attacks'])for h in a['head_ids']}
        proofs.append({'source_head_ids':list(byhead),'order':byhead,'crop':bounds,
                       'source_rail_and_contacts':p,'beam_count':p['complete_rail_proof']['count']})
    return proofs,graph['unit'],ids

def plan(case,candidate,segmentation,gray=None):
    case,candidate,segmentation=Path(case),Path(candidate),Path(segmentation)
    modified=gray is not None
    if gray is None:gray=cv2.imread(str(case/'source.png'),0)
    seg=load(segmentation);rd=reading(case)
    provenance_path=ROOT/f'round73/source-provenance-v1/{case.parent.name}/{case.name}/provenance.json'
    owned=load(provenance_path)['notes'];root=ET.parse(candidate).getroot()
    nodes=list(root.iter('note'));events=analyze(candidate)[1]
    assert len(nodes)==len(events)==len(owned)
    parts=write._plan_parts(rd);positions=write._align_systems(rd,parts)
    lengths=[1+max((max(c)for c in sy.columns if c),default=-1)for sy in rd.layout.systems]
    result={'case':str(case.resolve()),'candidate':str(candidate.resolve()),'proposals':[],'review':[],
        'source_override_for_counterexample':modified,'reference_used':False,
        'meter_and_unmarked_tuplet_absence_independently_certified':False,
        'inputs':[{'path':str(p.resolve()),'sha256':sha(p)}for p in [case/'source.png',
            case/'source.musicxml',case/'layout.json',case/'source.reading.json',provenance_path,candidate,segmentation]]}
    meter={};state=None
    for pi,part in enumerate(root.findall('part'),1):
        state=None
        for mi,m in enumerate(part.findall('measure'),1):
            for t in m.findall('attributes/time'):
                try:state=F(int(t.findtext('beats'))*4,int(t.findtext('beat-type')))
                except(TypeError,ValueError):state=None
            meter[pi,mi]=state
    for pi,part in enumerate(parts,1):
        if len(part.staves)!=2:continue
        for system,mapping in enumerate(positions):
            native=[mapping.get(i)for i in part.staves]
            if any(i is None for i in native):continue
            physical=[]
            for i in native:
                st=rd.layout.staves[i]
                matches=[si for si,s in enumerate(seg['staffs'])
                    if max(abs(staff_lines(s,(st.x0+st.x1)/2)[0]-st.y0),
                           abs(staff_lines(s,(st.x0+st.x1)/2)[-1]-st.y1))<.5*st.sp]
                if len(matches)!=1:break
                physical.append(matches[0])
            if len(physical)!=2:continue
            ss=[rd.layout.staves[i]for i in native];u=float(np.mean([s.sp for s in ss]))
            bounds=[max(0,round(min(s.x0 for s in ss)-u)),max(0,round(ss[0].y0-6*u)),
                    min(gray.shape[1],round(max(s.x1 for s in ss)+u)),min(gray.shape[0],round(ss[-1].y1+6*u))]
            beams,u,head_ids=local_graph(gray,seg,physical,bounds)
            byhead={}
            for j,b in enumerate(beams):
                for hi in b['source_head_ids']:byhead.setdefault(hi,[]).append(j)
            start=sum(lengths[:system])+1
            for column in range(lengths[system]):
                mi=start+column;record={'part':pi,'measure':mi,'system':system,'column':column}
                indexes=[i for i,e in enumerate(events)if e['part']==pi and e['measure_index']==mi]
                pitched=[i for i in indexes if events[i]['step']is not None]
                if len(pitched)<2 or len({int(events[i]['staff'])for i in pitched})!=2:continue
                reason=None;rows=[];used=set();group_ids=set()
                for i in indexes:
                    node=nodes[i];e=events[i]
                    if e['rest']:
                        if node.get('print-object')!='no' or owned[i]['proof']is not None:
                            reason='printed_or_source_owned_rest_requires_full_voice_clock';break
                        continue
                    if e['step']is None or e['grace']or e['chord']or node.find('time-modification')is not None:
                        reason='unpitched_grace_chord_or_tuplet_requires_separate_clock';break
                    p=owned[i]['proof']
                    if p is None or p['source_staff_index']not in native:
                        reason='source_symbol_identity_outside_physical_pair';break
                    q=p['source_box'];x,y=(q[0]+q[2])/2,(q[1]+q[3])/2
                    choices=[hi for hi in head_ids if np.linalg.norm((np.array(seg['heads'][hi]['center'])-[x,y])/u)<.4]
                    if len(choices)!=1 or choices[0]in used:
                        reason='independent_head_ownership_not_unique';break
                    hi=choices[0];head=seg['heads'][hi];used.add(hi)
                    if not head_ink(gray,{'head':head},u)['accepted']:
                        reason='source_head_ink_missing';break
                    options=byhead.get(hi,[])
                    if len(options)!=1:
                        reason='complete_unique_source_rail_missing';break
                    group=options[0];group_ids.add(group);levels=beams[group]['beam_count']
                    if not 1<=levels<=4 or source_dots(gray,head,u)!=[]:
                        reason='source_value_or_dot_ambiguous';break
                    duration=F(1,2**levels)
                    if F(e['duration'])!=duration or node.findtext('type')!={1:'eighth',2:'16th',3:'32nd',4:'64th'}[levels]:
                        reason='printed_value_disagrees_with_candidate_requires_value_fix';break
                    rows.append({'note_ordinal_with_rests':i,'head_id':hi,'symbol_index':p['symbol_index'],
                        'x':head['center'][0],'head_center':head['center'],'source_head':head,
                        'physical_staff_index':physical[native.index(p['source_staff_index'])],
                        'source_beam_index':group,'duration':str(duration),'original_onset':e['onset'],
                        'staff':e['staff'],'voice':e['voice']})
                if reason:
                    result['review'].append({**record,'reason':reason});continue
                rows.sort(key=lambda r:r['x'])
                if any(b['x']-a['x']<.65*u for a,b in zip(rows,rows[1:])):
                    result['review'].append({**record,'reason':'simultaneous_or_nonunique_attack_columns'});continue
                for group in group_ids:
                    # A physical rail establishes one temporal stream. Within
                    # the bar its member heads must be contiguous in x order.
                    rr=[j for j,r in enumerate(rows)if r['source_beam_index']==group]
                    if rr!=list(range(min(rr),max(rr)+1)):reason='interleaved_source_rails_need_polyphonic_clock';break
                if reason:
                    result['review'].append({**record,'reason':reason});continue
                length=meter.get((pi,mi))
                total=sum((F(r['duration'])for r in rows),F(0))
                if length is None or total!=length:
                    result['review'].append({**record,'reason':'complete_source_stream_does_not_fill_existing_meter',
                        'source_length':str(total),'existing_meter':str(length)});continue
                # Verify the actual bar boundaries through both physical staves.
                source_columns=[rd.layout.systems[system].columns[rd.layout.staves[i].pos]for i in native]
                if any(list(c).count(column)!=1 for c in source_columns):
                    result['review'].append({**record,'reason':'physical_bar_column_not_unique'});continue
                bar_boxes=[rd.layout.bar_box(i,c.index(column))for i,c in zip(native,source_columns)]
                left,right=float(np.mean([b[0]for b in bar_boxes])),float(np.mean([b[2]for b in bar_boxes]))
                bar_proofs=[]
                for x in [left,right]:
                    a=round(staff_lines(seg['staffs'][physical[0]],x)[0]);b=round(staff_lines(seg['staffs'][physical[1]],x)[-1])
                    options=[]
                    for xx in range(max(0,round(x-.4*u)),min(gray.shape[1],round(x+.4*u)+1)):
                        ink=gray[a:b+1,xx]<160
                        if ink.size and ink.mean()>.94:options.append({'x':xx,'support':float(ink.mean()),'source_y_bounds':[a,b]})
                    if not options:reason='actual_full_pair_barline_missing';break
                    bar_proofs.append(max(options,key=lambda q:q['support']))
                if reason:
                    result['review'].append({**record,'reason':reason});continue
                # A plausible omitted independent note with its own stem is a
                # coverage contradiction, even if the predicted stream fills time.
                extras=[]
                for hi in head_ids:
                    h=seg['heads'][hi];x,y=h['center']
                    if hi in used or not left+.4*u<x<right-.4*u:continue
                    if head_ink(gray,{'head':h},u)['accepted']and any(stem(gray,h,u,up)for up in [True,False]):extras.append(hi)
                if extras:
                    result['review'].append({**record,'reason':'unaccounted_source_head_with_stem','head_ids':extras});continue
                clock=F(0)
                for r in rows:r['onset']=str(clock);clock+=F(r['duration'])
                changed=[r for r in rows if r['onset']!=r['original_onset']]
                if changed:
                    result['proposals'].append({**record,'source_stream_length':str(total),'rows':rows,
                        'changed_note_ordinals':[r['note_ordinal_with_rests']for r in changed],
                        'source_barline_proofs':bar_proofs,'source_beams':[beams[i]for i in sorted(group_ids)],
                        'all_source_inventory_fully_verified':False,
                        'existing_meter_used_as_consistency_constraint':True,
                        'unmarked_tuplet_absence_certified':False,'reference_used':False})
    return result
