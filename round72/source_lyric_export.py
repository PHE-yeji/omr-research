"""Experimental source-positioned Chinese lyric candidates for multi-part pages.

OCR content and melisma completeness remain unverified. This layer adds only
uniquely positioned candidate syllables, retaining every original music event.
Ambiguities are reported; it does not fix source-note recognition or part order.
"""
import collections
import copy
import hashlib
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import cv2
import numpy as np
from scipy.optimize import linear_sum_assignment

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'scripts'),str(ROOT/'rhythm'),str(ROOT/'round9'),str(ROOT.parent/'optimal-omr/scripts')]
from octave_lines import staff_lines
from repair_octave import written_index
from score_mapping import align,read_notes
from source_assignment import assign
from run_checks import schema
from lxml import etree
from xml_events import analyze

sha = lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
load = lambda p:json.loads(Path(p).read_text(encoding='utf-8'))


def assign_characters(characters, anchors, unit):
    if not characters:
        return [],[]
    if not anchors:
        return [],[{'character':c,'reason':'no_source_bound_sung_attack'} for c in characters]
    matrix = np.full((len(characters),len(anchors)+len(characters)),1e6)
    for i,c in enumerate(characters):
        matrix[i,len(anchors)+i] = 4.0
        for j,n in enumerate(anchors):
            distance = abs(c['x']-n['x'])/unit
            if distance<=1.6:
                matrix[i,j] = distance*distance
    rr,cc = linear_sum_assignment(matrix)
    total = float(matrix[rr,cc].sum())
    accepted,rejected = [],[]
    for i,j in zip(rr,cc):
        if j>=len(anchors):
            rejected.append({'character':characters[i],'reason':'no_unique_nearby_note'})
            continue
        cost = matrix[i,j]
        matrix[i,j] = 1e6
        ar,ac = linear_sum_assignment(matrix)
        margin = float(matrix[ar,ac].sum()-total)
        matrix[i,j] = cost
        if margin<.25:
            rejected.append({'character':characters[i],'reason':'ambiguous_syllable_to_attack','margin':margin})
        else:
            accepted.append({'character':characters[i],'note':anchors[j],'distance_spaces':float(cost**.5),'assignment_margin':margin})
    accepted.sort(key=lambda r:r['character']['x'])
    conflicts = set()
    for a,b in zip(accepted,accepted[1:]):
        if a['note']['ordinal']>=b['note']['ordinal']:
            conflicts.update([a['note']['ordinal'],b['note']['ordinal']])
    if conflicts:
        rejected.extend({'character':r['character'],'reason':'source_reading_order_conflict'}for r in accepted if r['note']['ordinal'] in conflicts)
        accepted = [r for r in accepted if r['note']['ordinal'] not in conflicts]
    return accepted,rejected


def physical_roles(seg,systems):
    result = {}
    for si,staff in enumerate(seg['staffs']):
        p = np.array([q['source_lines']for q in staff['points']])
        ys = np.median(p[:,:,1],axis=0)
        u = float(np.median(np.diff(ys)))
        hits = []
        for row in systems:
            for pi,part in enumerate(row['parts']):
                other = np.array([q['source_lines']for q in part['points']])
                py = np.median(other[:,:,1],axis=0)
                if any(abs(y-ys[0])<.5*u for y in py[::5]):
                    hits.append({'system':row['index'],'part_slot':pi,'grandstaff':part['is_grandstaff']})
        if len(hits)==1:
            result[si] = hits[0]
    return result


def characters(row):
    source = [char for segment in row['segments'] for char in segment['characters']]
    skipped = set()
    opening = None
    for i,char in enumerate(source):
        if char['text'] in ['(','（']:
            opening = i
        elif char['text'] in [')','）'] and opening is not None:
            content = ''.join(c['text']for c in source[opening+1:i])
            if content in ['合','齐','独','女独','男独'] or any(w in content for w in ['第一遍','第二遍','女声','男声','独唱','合唱','齐唱']):
                skipped.update(range(opening,i+1))
            opening = None
    chars = []
    for i,char in enumerate(source):
        if i in skipped:
            continue
        text = char['text']
        if len(text)==1 and '\u4e00'<=text<='\u9fff':
            point = np.asarray(char['box'])
            chars.append({**char,'x':float(point[:,0].mean()),'syllable_text':text})
        elif text in ['(','（',')','）']:
            continue
        elif text.strip() and chars and all(not c.isalnum() for c in text):
            chars[-1]['syllable_text'] += text
    return chars


def plan(case,candidate,rows_path):
    case,candidate,rows_path = Path(case).resolve(),Path(candidate).resolve(),Path(rows_path).resolve()
    paths = [case/'source.png',case/'source.musicxml',case/'tokens.json',case/'segmentation.json',case/'systems.json',candidate,rows_path]
    seg,voices,systems = load(paths[3]),load(paths[2]),load(paths[4])
    row_data = load(rows_path)
    assert sha(case/'source.png')==row_data['source']['sha256']
    root = ET.parse(case/'source.musicxml').getroot()
    notes,reject = align(root,voices)
    current = read_notes(ET.parse(candidate).getroot())
    fields = ['part','measure','staff','voice','onset','duration','grace','chord','step','alter','octave']
    result = {'case':str(case),'base_candidate':str(candidate),'rows_path':str(rows_path),
              'inputs':[{'path':str(p),'sha256':sha(p)}for p in paths],
              'proposals':[],'review':[], 'reference_used':False,
              'text_accuracy_verified':False,'melisma_and_lyric_completeness_verified':False}
    if reject or len(notes)!=len(current) or any(any(a[k]!=b[k]for k in fields)for a,b in zip(notes,current)):
        result['review'].append({'reason':'unverified_existing_music_event_identity'})
        return result
    # Variable/hiding staff layouts preclude modulo-by-system-index mapping.
    # Locate the proposed physical staff from page geometry, retaining the
    # original part and voice only for target identity, not for staff selection.
    gray = cv2.imread(str(case/'source.png'),0)
    physical_notes = [{**n,'part':1,'staff':'1'}for n in notes]
    assignments,contexts = assign(physical_notes,seg,[],gray,1,{1:0},written_index)
    roles = physical_roles(seg,systems)
    bystaff = collections.defaultdict(list)
    for i,n in enumerate(notes):
        record = assignments.get(i)
        if record is None or record['assignment_ambiguous'] or record.get('reading_order_conflict') or n['grace']:
            continue
        if any(t.get('type')=='stop'for t in n['node'].findall('tie')):
            continue
        bystaff[record['staff_index']].append({'ordinal':i,'x':float(record['head']['center'][0]),
                'head_id':record['head_id'],'head_center':record['head']['center'],
                'assignment_margin':record['assignment_margin'],'part':n['part'],'staff':n['staff'],
                'voice':n['voice'],'measure':n['measure'],'onset':n['onset']})
    verse_count = collections.Counter()
    for row in row_data['rows']:
        si = row['staff_index']
        if not any('\u4e00'<=c<='\u9fff'for c in row['text']):
            continue
        role = roles.get(si)
        if role is None or role['grandstaff']:
            result['review'].append({'row_id':row['row_id'],'text':row['text'],'reason':'source_row_not_on_single_vocal_staff'})
            continue
        chars = characters(row)
        if not chars:
            continue
        verse_count[si] += 1
        verse = str(verse_count[si])
        eligible = [c for c in chars if c['confidence']>=.85]
        low = [c for c in chars if c['confidence']<.85]
        accepted,withheld = assign_characters(eligible,bystaff.get(si,[]),row['unit'])
        result['review'].extend({'row_id':row['row_id'],'text':r['character']['text'],'reason':r['reason']}for r in withheld)
        result['review'].extend({'row_id':row['row_id'],'text':r['text'],'reason':'low_ocr_confidence'}for r in low)
        for item in accepted:
            char,n = item['character'],item['note']
            identity = json.dumps([sha(case/'source.png'),row['row_id'],char['box'],char['syllable_text'],n['ordinal'],verse],ensure_ascii=False,sort_keys=True)
            result['proposals'].append({'xml_id':'source-lyric-'+hashlib.sha256(identity.encode()).hexdigest()[:20],
                'note_ordinal':n['ordinal'],'text':char['syllable_text'],'verse':verse,'source_row_id':row['row_id'],
                'source_box':char['box'],'source_staff_index':si,'source_role':role,'source_note_binding':n,
                'ocr_confidence':char['confidence'],'distance_spaces':item['distance_spaces'],
                'assignment_margin':item['assignment_margin'],'source_text_independently_verified':False})
    return result


def apply(p,candidate,target):
    candidate,target = Path(candidate),Path(target)
    assert all(sha(r['path'])==r['sha256']for r in p['inputs'])
    assert plan(p['case'],p['base_candidate'],p['rows_path'])==p,'Stale or modified lyric plan'
    original = ET.parse(p['base_candidate']).getroot()
    before = ET.tostring(original)
    root = ET.parse(candidate).getroot()
    existing = {l.get('id'):l for l in root.iter('lyric') if (l.get('id') or '').startswith('source-lyric-')}
    if existing:
        expected = {r['xml_id'] for r in p['proposals']}
        assert set(existing)==expected
        for r in p['proposals']:
            assert existing[r['xml_id']].findtext('text')==r['text'] and existing[r['xml_id']].get('number')==r['verse']
        restored = copy.deepcopy(root)
        for n in restored.iter('note'):
            for l in list(n.findall('lyric')):
                if l.get('id')in expected:
                    n.remove(l)
        assert ET.tostring(restored)==before
        target.write_bytes(candidate.read_bytes())
        return {'changes':0,'idempotent':True,'all_existing_events_unchanged':True,'reverse_restoration_exact':True,'schema_valid':True}
    assert ET.tostring(root)==before
    notes = read_notes(root)
    added = []
    for r in p['proposals']:
        n = notes[r['note_ordinal']]['node']
        assert not any(l.get('number','1')==r['verse'] for l in n.findall('lyric'))
        l = ET.SubElement(n,'lyric',{'number':r['verse'],'id':r['xml_id'],'placement':'below'})
        ET.SubElement(l,'syllabic').text = 'single'
        ET.SubElement(l,'text').text = r['text']
        added.append((n,l))
    final = ET.tostring(root)
    for n,l in added:
        n.remove(l)
    assert ET.tostring(root)==before
    ET.ElementTree(ET.fromstring(final)).write(target,encoding='utf-8',xml_declaration=True)
    schema().assertValid(etree.parse(str(target)))
    assert analyze(Path(p['base_candidate']))==analyze(target)
    return {'changes':len(added),'all_existing_events_unchanged':True,'reverse_restoration_exact':True,
            'schema_valid':True,'candidate_sha256':sha(target),'text_and_melisma_accuracy_verified':False}
