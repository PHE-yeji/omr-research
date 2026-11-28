"""Read complete two-staff source attacks around independently split bodies."""
import copy,json,sys
from fractions import Fraction as F
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_adjacent_whole import read as adjacent
from source_competing_staff_shapes import read as shapes
from source_backbone_values import stem
from source_shared_clock import source_dots
from source_quantized_clock import value,VALUES
from source_scaled_flags import read as flag
from source_small_clef_context import build as clefs,at
from ledger_pitch import read as ledger
from octave_lines import staff_lines
from source_paired_clock import physical_bars,coupled_rails
from source_actual_rests import read as rests
from source_chord_partition import partition
from source_ruler_pitch_v2 import read as ruler_pitch
from source_bare_stem_value import read as bare_stem_value
from source_shared_half_stem import read as shared_half_stem
from source_full_group_rails import extend as full_rails
from source_nonhead_curve import read as nonhead_curve
def read(g,seg,tt,u):
    context=clefs(g,seg,tt);pairs=[];consumed=set()
    for hid,h in enumerate(seg['heads']):
        proof=adjacent(g,h,u)
        if proof is None:continue
        ids=[j for j,q in enumerate(seg['heads'])if j==hid or any(np.hypot(*(np.array(q['center'])-b['center']))<.4*u for b in proof['bodies'])];ids=set(ids)
        if ids&consumed:continue
        consumed|=ids;x,y=h['center'];si=min(range(len(seg['staffs'])),key=lambda si:abs(np.mean(staff_lines(seg['staffs'][si],x))-y));pairs.append({'original_head_id':hid,'consumed_head_ids':sorted(ids),'staff_index':si,'proof':proof})
    candidates=[]
    for pair in pairs:
        sis=[pair['staff_index']//2*2,pair['staff_index']//2*2+1]
        if sis[-1]>=len(seg['staffs']):continue
        x=seg['heads'][pair['original_head_id']]['center'][0];bars=physical_bars(g,seg['staffs'][sis[0]],seg['staffs'][sis[1]],x,u);left=[b for b in bars if b['x']<min(b['center'][0]for b in pair['proof']['bodies'])-.4*u];right=[b for b in bars if b['x']>max(b['center'][0]for b in pair['proof']['bodies'])+.4*u]
        if not left or not right:continue
        lb,rb=max(left,key=lambda b:b['x']),min(right,key=lambda b:b['x']);key=(tuple(sis),lb['x'],rb['x'])
        if any(q['key']==key for q in candidates):continue
        bounds_pairs=[p for p in pairs if p['staff_index']in sis and lb['x']<seg['heads'][p['original_head_id']]['center'][0]<rb['x']];skip={i for p in bounds_pairs for i in p['consumed_head_ids']};rows=[];issues=[];nonheads=[]
        physical=[]
        for hid,h in enumerate(seg['heads']):
            x,y=h['center']
            if hid in skip or not lb['x']+.3*u<x<rb['x']-.3*u:continue
            si=min(sis,key=lambda si:abs(np.mean(staff_lines(seg['staffs'][si],x))-y));ys=staff_lines(seg['staffs'][si],x)
            if ys[0]-5*u<y<ys[-1]+5*u:physical.append({'id':f'h{hid}','head':h,'staff_index':si,'original_head_ids':[hid]})
        for p in bounds_pairs:
            for b in p['proof']['bodies']:physical.append({'id':f'h{p["original_head_id"]}-{b["kind"]}','head':b['head'],'staff_index':p['staff_index'],'original_head_ids':p['consumed_head_ids'],'adjacent_pair':p,'split_body':b})
        for row in physical:
            h=row['head'];si=row['staff_index'];staff=seg['staffs'][si];x,y=h['center'];cp=at(context,si,x)
            shape=[row['split_body']]if row.get('split_body')else[q for q in shapes(g,h,staff,u)if q['accepted']and np.hypot(*(np.array(q['center'])-h['center']))<.35*u]
            if len(shape)!=1:
                nh=nonhead_curve(g,h,staff,u)
                if nh['accepted']:nonheads.append({'id':row['id'],'head':h,'staff_index':si,'proof':nh});continue
                issues.append({'head':row['id'],'reason':'positive_source_head_kind_not_unique','nonhead_curve_review':nh});continue
            shape=shape[0];geo=None if cp is None else ruler_pitch(g,h,staff,cp[0],u,shape)
            if geo is None:issues.append({'head':row['id'],'reason':'independent_pitch_geometry_unproved'});continue
            ss=row['split_body']['actual_stems']if row.get('split_body')else[s for up in[True,False]if(s:=stem(g,h,u,up))is not None];kind=shape['kind'];dd=source_dots(g,h,u)
            if not ss and kind=='half':ss=shared_half_stem(g,{**row,'shape_proof':shape,'physical_staff':staff},physical,u)
            if dd is None or len(dd)>1:issues.append({'head':row['id'],'reason':'source_dot_count_not_unique'});continue
            if kind=='whole':
                if ss:issues.append({'head':row['id'],'reason':'whole_body_has_connected_stem'});continue
                v={'type':'whole','dots':len(dd),'beam_level':0,'up':None,'stem':None}
            elif len(ss)!=1:issues.append({'head':row['id'],'reason':'single_actual_stem_unproved'});continue
            elif kind=='half':v={'type':'half','dots':len(dd),'beam_level':0,'up':ss[0]['direction']=='up','stem':ss[0]}
            else:
                v=value(g,h,staff,u)
                if v is None and row.get('adjacent_pair'):v=bare_stem_value(g,h,staff,u,row['adjacent_pair']['proof']['bodies'])
                if v is None:
                    fp=flag(g,h,staff,u,ss[0]['direction']=='up')
                    if fp and fp['accepted']:v={'type':{1:'eighth',2:'16th',3:'32nd',4:'64th'}[fp['level']],'dots':len(dd),'up':ss[0]['direction']=='up','stem':ss[0],'flag':fp,'beam_level':fp['level']}
                if v is None or v['type']in['half','whole']or v['dots']!=len(dd):issues.append({'head':row['id'],'reason':'filled_body_value_unproved'});continue
            row.update(shape_proof=shape,value=v,source_dots=dd,duration=str(VALUES[v['type']]*(F(3,2)if v['dots']else 1)),geometry=geo,step='CDEFGAB'[geo['index']%7],octave=geo['index']//7,x=x,staff=str(sis.index(si)+1));rows.append(row)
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
        actual_rest=rests(g,seg,sis,[lb,rb],u)
        if actual_rest['uncertain']:issues.append({'reason':'rest_dot_uncertain','evidence':actual_rest['uncertain']})
        for rr in actual_rest['rows']:attacks.append({'id':len(attacks),'staff':rr['staff'],'x':rr['x'],'column_x':rr['x'],'duration':rr['duration'],'heads':[],'type':rr['type'],'dots':rr['dots'],'rest':True,'proof':rr})
        rail_rows=[{**r,'head_id':i,'ordinal':i}for i,r in enumerate(rows)if r['value']['beam_level']and not r['value'].get('flag')];beams,covered=coupled_rails(g,rail_rows,u)
        beams,covered=full_rails(g,rail_rows,beams,u)
        if covered!={r['ordinal']for r in rail_rows}:issues.append({'reason':'complete_rail_inventory_unproved'})
        candidates.append({'key':key,'staff_indices':sis,'barlines':[lb,rb],'paired_body_proofs':bounds_pairs,'rows':rows,'attacks':attacks,'source_rails':beams,'issues':issues,'source_nonhead_exclusions':nonheads,'reference_used':False})
    return {'candidates':candidates,'clef_context':context,'reference_used':False}
