"""Read complete two-staff source attacks around independently split bodies."""
import copy,json,sys
from fractions import Fraction as F
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_adjacent_whole import read as adjacent
from source_consensus_staff_shapes import read as shapes
from source_extended_stem import stem
from source_shared_clock import source_dots
from source_quantized_clock import value,VALUES
from source_scaled_flags import read as flag
from source_small_clef_context import build as clefs,at
from ledger_pitch import read as ledger
from octave_lines import staff_lines
from source_paired_clock import physical_bars,coupled_rails
from source_actual_rests import read as rests
from source_chord_partition import partition
from source_consensus_ruler_pitch import read as ruler_pitch
from source_bare_stem_value import read as bare_stem_value
from source_shared_half_stem import read as shared_half_stem
from source_full_group_rails import extend as full_rails
from source_nonhead_curve import read as nonhead_curve
from source_consensus_mixed_bodies import read as mixed
from source_attached_stem_values import read as role_values,trace as role_rails
from source_consensus_preserved_grace import read as reduced_grace
from source_retained_hollow_clusters import augment as recover
def read(g,seg,tt,u,search_points=None):
    seg=recover(g,seg,u)
    context=clefs(g,seg,tt);pairs=[];consumed=set();mixed_pairs=[]
    for hid,h in enumerate(seg['heads']):
        if h.get('hollow_cluster_proof'):continue
        proof=adjacent(g,h,u)
        if proof is None:continue
        ids=[j for j,q in enumerate(seg['heads'])if j==hid or any(np.hypot(*(np.array(q['center'])-b['center']))<.4*u for b in proof['bodies'])];ids=set(ids)
        if ids&consumed:continue
        consumed|=ids;x,y=h['center'];si=min(range(len(seg['staffs'])),key=lambda si:abs(np.mean(staff_lines(seg['staffs'][si],x))-y));pairs.append({'original_head_id':hid,'consumed_head_ids':sorted(ids),'staff_index':si,'proof':proof})
    for hid,h in enumerate(seg['heads']):
        if h.get('hollow_cluster_proof'):continue
        if hid in consumed:continue
        x,y=h['center'];si=min(range(len(seg['staffs'])),key=lambda si:abs(np.mean(staff_lines(seg['staffs'][si],x))-y));proof=mixed(g,h,seg['staffs'][si],u)
        if proof is None:continue
        ids={hid}|{j for j,q in enumerate(seg['heads'])if any(np.hypot(*(np.array(q['center'])-b['center']))<.4*u for b in proof['bodies'])}
        if ids&consumed:continue
        consumed|=ids;mixed_pairs.append({'original_head_id':hid,'consumed_head_ids':sorted(ids),'staff_index':si,'proof':proof})
    candidates=[]
    windows=[]
    for upper_index in range(0,len(seg['staffs'])-1,2):
        sis=[upper_index,upper_index+1];upper,lower=[seg['staffs'][i]for i in sis]
        xs=[p['source_lines'][0][0]for p in upper['points']];mid=sum(xs)/len(xs)
        bars=physical_bars(g,upper,lower,mid,u)
        for lb,rb in zip(bars,bars[1:]):
            if rb['x']-lb['x']>3*u:windows.append((sis,lb,rb))
    for sis,lb,rb in windows:
        if search_points is not None:
            selected=False
            for point in search_points:
                if point is None or not lb['x']<point[0]<rb['x']:continue
                nearest=min(range(len(seg['staffs'])),key=lambda si:abs(np.mean(staff_lines(seg['staffs'][si],point[0]))-point[1]))
                if nearest in sis:selected=True;break
            if not selected:continue
        key=(tuple(sis),lb['x'],rb['x'])
        bounds_pairs=[p for p in pairs if p['staff_index']in sis and lb['x']<seg['heads'][p['original_head_id']]['center'][0]<rb['x']];bounds_mixed=[p for p in mixed_pairs if p['staff_index']in sis and lb['x']<seg['heads'][p['original_head_id']]['center'][0]<rb['x']];skip={i for p in bounds_pairs+bounds_mixed for i in p['consumed_head_ids']};rows=[];issues=[];nonheads=[]
        for q in seg['hollow_cluster_recovery']['unresolved_removed_regions']:
            if q['staff_index']in sis and lb['x']<q['head']['center'][0]<rb['x']:issues.append({'reason':'removed_original_source_region_unresolved','source_region':q})
        physical=[]
        for hid,h in enumerate(seg['heads']):
            x,y=h['center']
            if hid in skip or not lb['x']+.3*u<x<rb['x']-.3*u:continue
            si=min(sis,key=lambda si:abs(np.mean(staff_lines(seg['staffs'][si],x))-y));ys=staff_lines(seg['staffs'][si],x)
            if ys[0]-5*u<y<ys[-1]+5*u:physical.append({'id':f'h{hid}','head':h,'staff_index':si,'original_head_ids':[hid]})
        for p in bounds_pairs:
            for b in p['proof']['bodies']:physical.append({'id':f'h{p["original_head_id"]}-{b["kind"]}','head':b['head'],'staff_index':p['staff_index'],'original_head_ids':p['consumed_head_ids'],'adjacent_pair':p,'split_body':b})
        for p in bounds_mixed:
            for b in p['proof']['bodies']:physical.append({'id':f'h{p["original_head_id"]}-{b["kind"]}','head':b['head'],'staff_index':p['staff_index'],'original_head_ids':p['consumed_head_ids'],'mixed_pair':p,'split_body':b})
        source_graces=[]
        for row in physical:
            h=row['head'];si=row['staff_index'];staff=seg['staffs'][si];x,y=h['center'];cp=at(context,si,x)
            recovered=h.get('hollow_cluster_proof')
            gp=reduced_grace(g,h,staff,u)if max(h['size'])<1.2*u and not row.get('split_body')and not any(stem(g,h,u,up)is not None for up in[True,False])else None
            if gp:
                source_graces.append({**row,'source_grace_proof':gp});continue
            shape=[recovered['shape']]if recovered else[row['split_body']]if row.get('split_body')else[q for q in shapes(g,h,staff,u)if q['accepted']and np.hypot(*(np.array(q['center'])-h['center']))<.35*u]
            if len(shape)!=1:
                nh=nonhead_curve(g,h,staff,u)
                if nh['accepted']:nonheads.append({'id':row['id'],'head':h,'staff_index':si,'proof':nh});continue
                issues.append({'head':row['id'],'reason':'positive_source_head_kind_not_unique','nonhead_curve_review':nh});continue
            shape=shape[0];geo=None if cp is None else ruler_pitch(g,h,staff,cp[0],u,shape)
            if geo is None:issues.append({'head':row['id'],'reason':'independent_pitch_geometry_unproved'});continue
            ss=[recovered['stem']]if recovered else row['split_body']['actual_stems']if row.get('split_body')else[s for up in[True,False]if(s:=stem(g,{'center':shape['center'],'size':shape['size']},u,up))is not None];kind=shape['kind'];dd=recovered['dots']if recovered else source_dots(g,h,u)
            if not ss and kind=='half':ss=shared_half_stem(g,{**row,'shape_proof':shape,'physical_staff':staff},physical,u)
            if dd is None or len(dd)>1:issues.append({'head':row['id'],'reason':'source_dot_count_not_unique'});continue
            if kind=='whole':
                if ss:issues.append({'head':row['id'],'reason':'whole_body_has_connected_stem'});continue
                v={'type':'whole','dots':len(dd),'beam_level':0,'up':None,'stem':None}
            elif kind=='half':
                if len(ss)!=1:issues.append({'head':row['id'],'reason':'single_actual_hollow_stem_unproved'});continue
                v={'type':'half','dots':len(dd),'beam_level':0,'up':ss[0]['direction']=='up','stem':ss[0]}
            else:
                vv=role_values(g,h,staff,u)
                if not vv:issues.append({'head':row['id'],'reason':'actual_filled_stem_roles_unproved'});continue
                for v in vv:
                    role=copy.deepcopy(row);role.update(id=row['id']+('-'+v['stem']['direction']if len(vv)>1 else''),physical_body_id=row['id'],two_actual_stem_roles=len(vv)==2,shape_proof=shape,value=v,source_dots=dd,geometry=geo,step='CDEFGAB'[geo['index']%7],octave=geo['index']//7,x=x,staff=str(sis.index(si)+1));rows.append(role)
                continue
            row.update(shape_proof=shape,value=v,source_dots=dd,geometry=geo,step='CDEFGAB'[geo['index']%7],octave=geo['index']//7,x=x,staff=str(sis.index(si)+1));rows.append(row)
        actual_links,rail_issues=role_rails(g,rows,u);issues+=rail_issues
        for r in rows:
            v=r['value']
            if v['type']is None:r['duration']=None
            else:r['duration']=str(VALUES[v['type']]*(F(3,2)if v['dots']else 1))
        timed=[r for r in rows if r['duration']is not None]
        if len(timed)!=len(rows):
            candidates.append({'key':key,'staff_indices':sis,'barlines':[lb,rb],'rows':rows,'attacks':[],'source_rails':[],'issues':issues,'source_nonhead_exclusions':nonheads,'mixed_body_proofs':bounds_mixed,'reference_used':False});continue
        # Chords require the very same measured stem and free end, not equal
        # decoder voice, order, or guessed temporal simultaneity.
        attacks=[];used=set()
        for r in sorted(rows,key=lambda r:(r['x'],r['id'])):
            if r['id']in used:continue
            ss=r['value']['stem'];members=[r]
            if ss is not None:
                for q in rows:
                    tt=q['value']['stem']
                    if q is r or q['id']in used or q['staff']!=r['staff']or tt is None:continue
                    if tt['direction']==ss['direction']and abs(tt['x']-ss['x'])<.18*u and abs(tt['free_y']-ss['free_y'])<.2*u:
                        if(q['value']['type'],q['value']['dots'])!=(r['value']['type'],r['value']['dots']):issues.append({'head':q['id'],'reason':'shared_actual_stem_value_conflict'});continue
                        members.append(q)
            used.update(q['id']for q in members);attacks.append({'id':len(attacks),'staff':r['staff'],'x':float(np.mean([q['x']for q in members])),'column_x':float(np.mean([q['x']for q in members])),'duration':r['duration'],'heads':[q['id']for q in members],'type':r['value']['type'],'dots':r['value']['dots'],'rest':False})
        for p in bounds_pairs:
            related=[a for a in attacks if any(q['id']in a['heads']and q.get('adjacent_pair')==p for q in rows)]
            if len(related)!=2:issues.append({'reason':'paired_bodies_not_two_attacks'});continue
            column=min(a['x']for a in related)
            for a in related:a['column_x']=column;a['paired_same_pitch_adjacent_column']=p['proof']
        for p in bounds_mixed:
            if not p['proof']['same_pitch_column']:continue
            related=[a for a in attacks if any(q['id']in a['heads']and q.get('mixed_pair')==p for q in rows)]
            if len(related)!=2:issues.append({'reason':'mixed_same_pitch_bodies_not_two_attacks'});continue
            for a in related:a['column_x']=min(b['x']for b in related)
        actual_rest=rests(g,seg,sis,[lb,rb],u)
        if actual_rest['uncertain']:issues.append({'reason':'rest_dot_uncertain','evidence':actual_rest['uncertain']})
        for rr in actual_rest['rows']:attacks.append({'id':len(attacks),'staff':rr['staff'],'x':rr['x'],'column_x':rr['x'],'duration':rr['duration'],'heads':[],'type':rr['type'],'dots':rr['dots'],'rest':True,'proof':rr})
        indices={r['id']:i for i,r in enumerate(rows)};beams=[{**b,'ordinals':[indices[hid]for hid in b['source_role_ids']]}for b in actual_links]
        covered={i for b in beams for i in b['ordinals']};expected={i for i,r in enumerate(rows)if r['value']['beam_level']and not r['value'].get('flag')}
        if covered!=expected:issues.append({'reason':'complete_role_rail_inventory_unproved'})
        candidates.append({'key':key,'staff_indices':sis,'barlines':[lb,rb],'paired_body_proofs':bounds_pairs,'mixed_body_proofs':bounds_mixed,'rows':rows,'attacks':attacks,'source_rails':beams,'issues':issues,'source_nonhead_exclusions':nonheads,'source_reduced_graces':source_graces,'reference_used':False})
    return {'candidates':candidates,'clef_context':context,'hollow_cluster_recovery':seg['hollow_cluster_recovery'],'reference_used':False}
