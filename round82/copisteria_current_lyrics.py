"""Provisional lyrics anchored to exactly replayed emitted source symbols.

Text, completeness, condensed choir roles and melismas remain unverified.
Unlike decoder-attention matching, this adapter uses the owning detector's
actual emitted head boxes; it still rejects ambiguous syllable ownership.
"""
import collections
import copy
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/'round73'),str(Path(__file__).resolve().parents[1]/'round73/copisteria-source/src'),str(Path(__file__).resolve().parents[1]/'round78')]
from copisteria_replay import reading
from current_source_ownership import provenance as current_owners
from copisteria import write

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'round77'),str(ROOT/'round76'),str(ROOT/'round75'),str(ROOT/'round72'),str(ROOT/'scripts'),str(ROOT/'round9'),
              str(ROOT.parent/'optimal-omr/scripts')]
from source_lyric_export import physical_roles
from source_polyphonic_lyric_order import assign as chronological_assign
from source_lyric_characters import characters
from octave_lines import staff_lines
from xml_events import analyze
from run_checks import schema
from lxml import etree
from copisteria_lyrics_chord_attacks import coalesce

load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def plan(case,candidate,rows_path):
    case,candidate,rows_path=Path(case),Path(candidate),Path(rows_path)
    work,page=case.parent.name,case.name
    homr=ROOT/f'round72/homr-first-v1/{work}/{page}'
    provenance_path=ROOT/f'round73/source-provenance-v1/{work}/{page}/provenance.json'
    proof={'notes':current_owners(f'{work}/{page}')}
    assert all(r.get('proof')for r in proof['notes']if r['pitched'])
    rows=load(rows_path)
    assert sha(case/'source.png')==rows['source']['sha256']
    rd=reading(case);seg=load(homr/'segmentation.json')
    source_roles=physical_roles(seg,load(homr/'systems.json'))
    plans=write._plan_parts(rd);place=write._align_systems(rd,plans)
    native_roles={}
    for system,mapping in enumerate(place):
        for pi,part in enumerate(plans,1):
            for slot in part.staves:
                staff=mapping.get(slot)
                if staff is not None:
                    native_roles[staff]={'part':pi,'grandstaff':len(part.staves)==2,
                        'system':system,'reader_layout_part_identity_verified':False}
    current=ET.parse(candidate).getroot()
    source_events=analyze(candidate)[1]
    notes=list(current.iter('note'))
    assert len(notes)==len(proof['notes'])
    anchors=collections.defaultdict(list)
    for ordinal,(n,owned)in enumerate(zip(notes,proof['notes'])):
        if n.find('pitch')is None or n.find('grace')is not None :
            continue
        source=owned['proof']
        if source is None or source['source_box']is None:
            continue
        si=source['source_staff_index'];role=native_roles.get(si)
        if role is None or role['grandstaff']:
            continue
        assert owned['part']==role['part'],'Source part provenance no longer matches candidate'
        x0,y0,x1,y1=source['source_box']
        anchors[si].append({'ordinal':ordinal,'x':(x0+x1)/2,'head_center':[(x0+x1)/2,(y0+y1)/2],
            'source_symbol':source['symbol_index'],'source_box':source['source_box'],
            'source_staff':si,'part':owned['part'],'measure':owned['measure'],
            'staff':owned['staff'],'voice':owned['voice'],'exact_owning_writer_identity':not source.get('independent_source_recovery',False),'composed_current_source_identity':True,
            'tie_stop_retained':any(t.get('type')=='stop'for t in n.findall('tie'))})
    result={'case':str(case.resolve()),'base_candidate':str(candidate.resolve()),
            'rows_path':str(rows_path.resolve()),'proposals':[],'review':[],
            'source_text_accuracy_verified':False,'melisma_and_lyric_completeness_verified':False,
            'reference_used':False,'inputs':[{'path':str(p.resolve()),'sha256':sha(p)}for p in
                [case/'source.png',case/'source.musicxml',case/'layout.json',case/'source.reading.json',
                 homr/'segmentation.json',homr/'systems.json',provenance_path,candidate,rows_path]]}
    counts=collections.Counter()
    for row in rows['rows']:
        chars=characters(row)
        if not chars:
            continue
        physical=seg['staffs'][row['staff_index']]
        x=(row['box'][0]+row['box'][2])/2
        ys=staff_lines(physical,x)
        matches=[i for i,s in enumerate(rd.layout.staves)
                 if max(abs(s.y0-ys[0]),abs(s.y1-ys[-1]))<.5*row['unit']]
        role=source_roles.get(row['staff_index'])
        if role is None or role['grandstaff']or len(matches)!=1 or native_roles.get(matches[0],{}).get('grandstaff',True):
            result['review'].append({'row_id':row['row_id'],'text':row['text'],
                'reason':'independent_single_vocal_staff_role_not_confirmed'});continue
        si=matches[0];counts[si]+=1;verse=str(counts[si])
        eligible=[c for c in chars if c['confidence']>=.85 or c.get('source_repeat_match')]
        prepared=coalesce(anchors.get(si,[]),notes,source_events,row['unit'])
        accepted,rejected=chronological_assign(eligible,prepared,row['unit'],source_events)
        retained=[]
        for m in accepted:
            if m['note'].get('tie_stop_retained')and (not m['character'].get('source_glyph_proof')or m['distance_spaces']>.45):
                rejected.append({'character':m['character'],'reason':'tied_note_requires_unique_printed_glyph_with_tight_source_alignment'})
            else:retained.append(m)
        accepted=retained
        result['review'].extend({'row_id':row['row_id'],'text':c['text'],'reason':'low_ocr_confidence'}for c in chars if c['confidence']<.85 and not c.get('source_repeat_match'))
        result['review'].extend({'row_id':row['row_id'],'text':r['character']['text'],'reason':r['reason']}for r in rejected)
        for match in accepted:
            char,n=match['character'],match['note']
            identity=json.dumps([sha(case/'source.png'),row['row_id'],char['box'],n['source_symbol'],verse],sort_keys=True)
            result['proposals'].append({'id':'source-copisteria-lyric-'+hashlib.sha256(identity.encode()).hexdigest()[:20],
                'text':char['syllable_text'],'verse':verse,'note_ordinal_with_rests':n['ordinal'],
                'source_box':char['box'],'source_row_id':row['row_id'],'physical_homr_staff':row['staff_index'],
                'note':n,'role':native_roles[si],'ocr_confidence':char['confidence'],
                'distance_spaces':match['distance_spaces'],'assignment_margin':match['assignment_margin'],
                'source_text_independently_verified':False,'source_repeat_match':char.get('source_repeat_match'),'source_horizontal_text_support':char.get('source_horizontal_text_support')})
    return result
