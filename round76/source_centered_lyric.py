"""Source beam evidence for a single parenthesized syllable centered on two notes.

Only the first attack receives text. This does not infer a complete melisma or
create any extension, performance duration, note, tie or slur.
"""
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'round75'),str(ROOT/'round74'),str(ROOT/'round73'),str(ROOT/'round72'),str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT.parent/'optimal-omr/scripts')]
from source_crossstaff_clock import local_graph
from source_spacing_positions import glyph_groups
from source_lyric_export import assign_characters
from xml_events import analyze

load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))

def plan(case,candidate,rows,gray):
    case=Path(case);candidate=Path(candidate);work,page=case.parent.name,case.name
    seg=load(ROOT/f'round72/homr-first-v1/{work}/{page}/segmentation.json')
    ownership=load(ROOT/f'round73/source-provenance-v1/{work}/{page}/provenance.json')['notes']
    nodes=list(ET.parse(candidate).getroot().iter('note'));events=analyze(candidate)[1]
    anchors=[]
    for ordinal,(node,own)in enumerate(zip(nodes,ownership)):
        proof=own['proof']
        if node.find('pitch')is None or node.find('grace')is not None or node.find('chord')is not None:continue
        if any(t.get('type')=='stop'for t in node.findall('tie'))or not proof or not proof.get('source_box'):continue
        x0,y0,x1,y1=proof['source_box']
        anchors.append({'ordinal':ordinal,'x':(x0+x1)/2,'y':(y0+y1)/2,'source_box':proof['source_box'],
            'source_staff':proof['source_staff_index'],'physical_source_symbol':proof['symbol_index']})
    proposals=[];reviews=[]
    for row in rows:
        unit=row['unit'];h=row['bottom']-row['top'];gg=glyph_groups(gray,row)
        chars=[c for segment in row['segments']for c in segment['characters']]
        for i,char in enumerate(chars):
            if not 0<i<len(chars)-1:continue
            if chars[i-1]['text']not in ['(','（']or chars[i+1]['text']not in [')','）']:continue
            if char['confidence']<.85 or not char.get('source_glyph_proof'):continue
            proof=char['source_glyph_proof']
            if not any(all(g[k]==proof[k]for k in ['box','ink_pixels','height','width'])for g in gg):continue
            x=float(np.asarray(char['box'])[:,0].mean());physical=row['staff_index']
            available=[a for a in anchors if a['source_staff']==physical]
            # Parentheses are also source OCR hypotheses, with real adjacent ink.
            parenthesis_ink=[]
            for bracket in [chars[i-1],chars[i+1]]:
                q=np.asarray(bracket['box']);x0,y0=np.floor(q.min(axis=0)).astype(int);x1,y1=np.ceil(q.max(axis=0)).astype(int)
                a,b=max(0,x0),min(gray.shape[1],x1);c,d=max(0,y0),min(gray.shape[0],y1)
                ink=int(np.sum(gray[c:d,a:b]<150))
                parenthesis_ink.append({'box':bracket['box'],'source_ink_pixels':ink})
            if any(p['source_ink_pixels']<.15*h for p in parenthesis_ink):continue
            ordinary,_=assign_characters([{'text':char['text'],'x':x,'box':char['box']}],available,unit)
            if ordinary:continue
            left=sorted([a for a in available if a['x']<x],key=lambda a:-a['x'])
            right=sorted([a for a in available if a['x']>x],key=lambda a:a['x'])
            if not left or not right:continue
            a,b=left[0],right[0];ai,bi=a['ordinal'],b['ordinal']
            if bi!=ai+1 or not 2.5*unit<=b['x']-a['x']<=6*unit:continue
            if abs(x-(a['x']+b['x'])/2)>.45*unit:continue
            ea,eb=events[ai],events[bi]
            if any(ea[k]!=eb[k]for k in ['part','measure_index','voice','staff']):continue
            if F(eb['onset'])!=F(ea['onset'])+F(ea['duration']):continue
            if nodes[ai].find("beam[@number='1']")is None or nodes[bi].find("beam[@number='1']")is None:continue
            if nodes[ai].findtext("beam[@number='1']")!='begin'or nodes[bi].findtext("beam[@number='1']")!='end':continue
            in_span=[c for c in chars if len(c['text'])==1 and '\u4e00'<=c['text']<='\u9fff'
                and a['x']-.2*unit<=float(np.asarray(c['box'])[:,0].mean())<=b['x']+.2*unit]
            if len(in_span)!=1:continue
            source_heads=[]
            for anchor in [a,b]:
                matches=[hi for hi,head in enumerate(seg['heads'])if np.linalg.norm(np.asarray(head['center'])-[anchor['x'],anchor['y']])<.4*unit]
                if len(matches)!=1:break
                source_heads.append(matches[0])
            if len(source_heads)!=2:continue
            bounds=[max(0,round(a['x']-2*unit)),max(0,round(min(a['y'],b['y'])-6*unit)),
                min(gray.shape[1],round(b['x']+2*unit)),min(gray.shape[0],round(max(a['y'],b['y'])+6*unit))]
            beams,_,_=local_graph(gray,seg,[physical],bounds)
            matches=[beam for beam in beams if set(beam['source_head_ids'])==set(source_heads)]
            unique={json.dumps(p['source_rail_and_contacts']['complete_rail_proof'],sort_keys=True):p for p in matches}
            if len(unique)!=1:continue
            proposals.append({'text':char['text'],'row_id':row['row_id'],'source_box':char['box'],
                'note_ordinal_with_rests':ai,'group_member_ordinals':[ai,bi],
                'source_glyph_proof':proof,'source_centered_beam':next(iter(unique.values())),
                'parenthesis_source_ink':parenthesis_ink,'lyric_center':x,'first_attack_source_x':a['x'],
                'second_attack_source_x':b['x'],'source_head_ids':source_heads,
                'ocr_confidence':char['confidence'],'reference_used':False,
                'complete_melisma_and_voice_identity_verified':False})
    return {'proposals':proposals,'review':reviews,'reference_used':False}
