"""Attach source-parenthesized text using actual brackets and small-note groups.

No note, tie, slur, grace timing or lyric extension is inferred or changed.
"""
import copy
import json
import sys
import xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path
import cv2
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'round74'),str(ROOT/'round73'),str(ROOT/'round72'),str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT.parent/'optimal-omr/scripts')]
from source_glyph_groups import glyph_groups
from source_lyric_characters import characters
from source_lyric_export import assign_characters
import source_stem_contacts as contact_owner
from source_grace_corridor import read as corridor
from octave_lines import staff_lines
from xml_events import analyze

load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))

def head_ink(gray,box):
    x0,y0,x1,y1=box
    xa,xb=round(x0+.25*(x1-x0)),round(x1-.25*(x1-x0))
    ya,yb=round(y0+.25*(y1-y0)),round(y1-.25*(y1-y0))
    return float(np.mean(gray[ya:yb,xa:xb]<160))>=.55

def short_beam(gray,head_rows,principal_width,actual_lines):
    unit=float(np.median([r['box'][2]-r['box'][0]for r in head_rows])/1.25)
    x1,x2=[r['x']for r in head_rows];top=min(r['y']for r in head_rows)
    bounds=[max(0,round(x1-.2*unit)),max(0,round(top-5*unit)),
        min(gray.shape[1],round(x2+1.2*unit)),min(gray.shape[0],round(top-1.2*unit))]
    a,b,c,d=bounds
    lines=cv2.HoughLinesP((gray[b:d,a:c]<130).astype('uint8')*255,1,np.pi/1800,
        threshold=8,minLineLength=round(.8*(x2-x1)),maxLineGap=round(.15*unit))
    if lines is None:return None
    proofs={}
    for xx1,y1,xx2,y2 in lines[:,0]:
        xx1+=a;xx2+=a;y1+=b;y2+=b
        if xx2==xx1:continue
        slope=float((y2-y1)/(xx2-xx1));intercept=float(y1-slope*xx1)
        if not .15<=abs(slope)<=.65:continue
        beam={'slope':slope,'intercept':intercept,'attacks':[]}
        for j,r in enumerate(head_rows):
            beam['attacks'].append({'stem_x':r['x']+.45*unit,'head_ids':[j],
                'heads':[{'head_id':j,'head_center':[r['x'],r['y']],'stem_direction':'up','stem_x':r['x']+.45*unit}]})
        original=contact_owner.rails;contact_owner.rails=lambda image,beam,u:corridor(image,beam,u,actual_lines)
        try:proof=contact_owner.refine(gray,beam,unit)
        finally:contact_owner.rails=original
        if proof:
            key=json.dumps(proof['complete_rail_proof'],sort_keys=True);proofs[key]=proof
    if not proofs:return None
    candidates=list(proofs.values());middle=(x1+x2)/2
    centers=[p['complete_rail_proof']['fitted_ink_slope']*middle+p['complete_rail_proof']['fitted_ink_intercept']for p in candidates]
    if max(centers)-min(centers)>.25*unit:return None
    spans=[p['complete_rail_proof']['source_stem_contacts']for p in candidates]
    if any(max(abs(a-b)for a,b in zip(spans[0],span))>.2*unit for span in spans):return None
    return {'small_glyph_unit':unit,'agreeing_corridor_fits':len(candidates),'measured_small_head_widths':[r['box'][2]-r['box'][0]for r in head_rows],
        'principal_head_width':principal_width,'actual_stems_and_short_rails':next(iter(proofs.values())),
        'grace_values_and_performance_durations_not_inferred':True}

def plan(case,candidate,rows,gray):
    case=Path(case);candidate=Path(candidate)
    proof=load(ROOT/f'round73/source-provenance-v1/{case.parent.name}/{case.name}/provenance.json')['notes']
    nodes=list(ET.parse(candidate).getroot().iter('note'));events=analyze(candidate)[1]
    anchors={}
    for i,record in enumerate(proof):
        q=record['proof']
        if not q or not q.get('source_box')or nodes[i].find('pitch')is None:continue
        x0,y0,x1,y1=q['source_box']
        anchors[i]={'ordinal':i,'x':(x0+x1)/2,'y':(y0+y1)/2,'box':q['source_box'],
            'source_staff':q['source_staff_index'],'source_symbol':q['symbol_index']}
    segmentation=load(ROOT/f'round72/homr-first-v1/{case.parent.name}/{case.name}/segmentation.json')
    proposals=[]
    for row in rows:
        groups=glyph_groups(gray,row);unit=row['unit'];chars=characters(row)
        for char in chars:
            if char['confidence']<.85:continue
            g=char.get('source_glyph_proof')
            if not g or not g.get('paired_parenthesis_projection_separation'):continue
            actual=[p for p in groups if all(p[k]==g[k]for k in ['box','ink_pixels','height','width'])]
            if len(actual)!=1 or actual[0].get('paired_parenthesis_projection_separation')!=g.get('paired_parenthesis_projection_separation'):continue
            pair=g['paired_parenthesis_projection_separation'];left=float(np.mean(pair['left']['source_x_bounds']))
            right=float(np.mean(pair['right']['source_x_bounds']));x=g['x']
            # A second printed CJK syllable inside this bracket group precludes
            # the single-syllable offset interpretation.
            if sum(left<c['x']<right for c in chars)!=1:continue
            available=[r for i,r in anchors.items()if r['source_staff']==row['staff_index']
                and nodes[i].find('grace')is None and nodes[i].find('chord')is None]
            ordinary,_=assign_characters([char],available,unit)
            if ordinary:continue
            chosen=None;basis=None
            nearby=[a for a in available if abs(a['x']-left)<=.45*unit and head_ink(gray,a['box'])]
            if len(nearby)==1:
                a=nearby[0]
                # The actual leading bracket and a single duration-bearing head
                # align; there are no other heads inside the parenthesis span.
                intruders=[r for r in anchors.values()if r['source_staff']==row['staff_index']
                    and left+.5*unit<r['x']<right and r['ordinal']!=a['ordinal']]
                if not intruders:chosen=a;basis={'kind':'actual_leading_parenthesis_aligns_unique_regular_attack',
                    'leading_bracket_center':left,'source_head':a}
            if chosen is None:
                graces=sorted([a for i,a in anchors.items()if a['source_staff']==row['staff_index']
                    and nodes[i].find('grace')is not None and abs(a['x']-x)<1.8*unit],key=lambda a:a['ordinal'])
                if len(graces)!=2:continue
                ia,ib=[a['ordinal']for a in graces];principal=ib+1
                if ib!=ia+1 or principal not in anchors or nodes[principal].find('grace')is not None:continue
                a=anchors[principal]
                if any(any(events[i][k]!=events[principal][k]for k in ['part','measure_index','onset','voice','staff'])for i in [ia,ib]):continue
                if abs(graces[0]['x']-x)>.6*unit or not 0<a['x']-graces[-1]['x']<2*unit:continue
                start=nodes[ia].find('notations/slur');stops=nodes[principal].findall('notations/slur')
                if start is None or start.get('type')!='start'or not any(s.get('type')=='stop'and s.get('number')==start.get('number')for s in stops):continue
                pw=a['box'][2]-a['box'][0]
                if any(not .45<=(r['box'][2]-r['box'][0])/pw<=.8 for r in graces):continue
                if not all(head_ink(gray,r['box'])for r in graces+[a]):continue
                actual_lines=staff_lines(segmentation['staffs'][row['staff_index']],x)
                beam=short_beam(gray,graces,pw,actual_lines)
                if beam is None:continue
                chosen=a;basis={'kind':'two_actual_small_grace_heads_and_short_beam_before_principal',
                    'grace_ordinals':[ia,ib],'principal_ordinal':principal,'source_beam':beam,
                    'existing_slur_number':start.get('number')}
            if chosen:
                proposals.append({'text':char['text'],'row_id':row['row_id'],'source_row_id':row['row_id'],
                    'source_box':char['box'],'source_glyph_proof':g,'note_ordinal_with_rests':chosen['ordinal'],
                    'ocr_confidence':char['confidence'],'attachment_basis':basis,'reference_used':False,
                    'full_melisma_and_performance_verified':False})
    return {'proposals':proposals,'reference_used':False,'full_lyric_accuracy_verified':False}
