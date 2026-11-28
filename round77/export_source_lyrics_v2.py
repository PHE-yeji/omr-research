"""Add source-proved missing syllables; keep all existing XML nodes exact."""
import copy
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
import cv2

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'round76'),str(ROOT/'round75'),str(ROOT/'round73'),str(ROOT/'round72'),
    str(ROOT/'round73/copisteria-source/src'),str(ROOT/'round9'),str(ROOT.parent/'optimal-omr/scripts')]
from copisteria_lyrics_tie_text import plan as standard_plan
from source_parenthesis_attack_v3 import plan as parenthesis_plan
from source_glyph_groups import glyph_groups
from xml_events import analyze
from run_checks import schema
from lxml import etree

load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def export(work,page,output):
    output=Path(output);assert not output.exists();folder=f'{work}/page-{page:02}'
    case=ROOT/'round73/copisteria-first-v1'/folder
    pitch=ROOT/'round74/source-pitch-candidates-v1'/folder/'candidate.musicxml'
    base=ROOT/'round76/final-candidates-v3'/folder/'candidate.musicxml'
    rowsfile=ROOT/'round77/cross-view-rows-v2'/folder/'rows.json';rowsdata=load(rowsfile)
    source=case/'source.png';assert sha(source)==rowsdata['source']['sha256']
    gray=cv2.imread(str(source),0);p=standard_plan(case,pitch,rowsfile)
    parent=parenthesis_plan(case,pitch,rowsdata['rows'],gray)
    root=ET.parse(base).getroot();original=copy.deepcopy(root)
    nodes=list(root.iter('note'));pitchnodes=list(ET.parse(pitch).getroot().iter('note'))
    events=analyze(pitch)[1];clock=load(ROOT/'round74/combined-candidates-v2'/folder/'audit.json')
    removed={int(i)for i,r in clock['synthetic_tail_changes'].items()if r['remove']}
    retained=[i for i in range(len(pitchnodes))if i not in removed]
    assert len(retained)==len(nodes);native=dict(zip(retained,nodes))
    chars={};physical_roles={};verses={}
    for row in rowsdata['rows']:
        actual=glyph_groups(gray,row)
        for segment in row['segments']:
            for c in segment['characters']:
                proof=c.get('source_glyph_proof')
                if proof and any(all(g[k]==proof[k]for k in ['box','ink_pixels','width','height'])for g in actual):
                    chars[row['row_id'],c['text'],json.dumps(c['box'])]=c
    for proposal in p['proposals']:
        physical_roles.setdefault(proposal['source_row_id'],set()).add(proposal['role']['part'])
        verses.setdefault(proposal['source_row_id'],set()).add(proposal['verse'])
    proposals=list(p['proposals']);review=[]
    for r in parent['proposals']:
        rid=r['row_id'];parts=physical_roles.get(rid,set());vv=verses.get(rid,set())
        ordinal=r['note_ordinal_with_rests']
        if len(parts)!=1 or len(vv)!=1 or events[ordinal]['part']not in parts:
            review.append({'proposal':r,'reason':'independent_vocal_part_or_verse_not_unique'});continue
        identity=json.dumps([sha(source),rid,r['source_box'],ordinal],sort_keys=True)
        proposals.append({**r,'id':'source-parenthesis-lyric-'+hashlib.sha256(identity.encode()).hexdigest()[:20],
            'verse':next(iter(vv)),'source_row_id':rid,'source_text_independently_verified':False,
            'note':{'ordinal':ordinal,'part':events[ordinal]['part'],'x':(r['source_glyph_proof']['box'][0]+r['source_glyph_proof']['box'][2])/2}})
    added=[];conflicts=[];horizontal=[]
    for r in proposals:
        c=chars.get((r['source_row_id'],r['text'][:1],json.dumps(r['source_box'])))
        if c is None:
            review.append({'proposal':r,'reason':'source_glyph_ownership_not_recreated'});continue
        note=native[r['note_ordinal_with_rests']]
        existing=[l for l in note.findall('lyric')if l.get('number','1')==r['verse']]
        if existing:
            assert len(existing)==1
            if existing[0].findtext('text')!=r['text']:
                conflicts.append({'proposal':r,'existing_text':existing[0].findtext('text'),
                    'reason':'previous_text_retained_until_source_character_disagreement_is_resolved'})
            continue
        g=c['source_glyph_proof']
        if g['height']/g['width']<.25 and not c.get('source_horizontal_text_support'):
            horizontal.append({'proposal':r,'reason':'single_horizontal_stroke_text_unresolved'});continue
        if any(l.get('id')==r['id']for l in root.iter('lyric')):
            review.append({'proposal':r,'reason':'existing_source_lyric_identity_at_other_slot'});continue
        lyric=ET.SubElement(note,'lyric',{'id':r['id'],'number':r['verse'],'placement':'below'})
        ET.SubElement(lyric,'syllabic').text='single';ET.SubElement(lyric,'text').text=r['text']
        added.append({**r,'source_glyph_proof':g,'source_cross_view_support':c.get('source_cross_view_support'),
            'source_horizontal_text_support':c.get('source_horizontal_text_support'),
            'actual_music_tie_and_slur_nodes_unchanged':True})
    output.mkdir(parents=True);file=output/'candidate.musicxml'
    ET.ElementTree(root).write(file,encoding='utf-8',xml_declaration=True)
    schema().assertValid(etree.parse(str(file)));assert analyze(file)==analyze(base)
    restored=copy.deepcopy(root);ids={r['id']for r in added}
    for note in restored.iter('note'):
        for lyric in note.findall('lyric'):
            if lyric.get('id')in ids:note.remove(lyric)
    assert ET.tostring(restored)==ET.tostring(original)
    inputs=[source,pitch,base,rowsfile,ROOT/'round73/source-provenance-v1'/folder/'provenance.json',
        ROOT/'round74/combined-candidates-v2'/folder/'audit.json']
    result={'candidate':str(file.resolve()),'candidate_sha256':sha(file),'additions':added,
        'conflicts':conflicts,'horizontal_stroke_review':horizontal,'review':review,
        'standard_plan':p,'parenthesis_plan':parent,'all_previous_xml_nodes_exact':True,
        'all_actual_music_events_exact':True,'schema_valid':True,'reference_used':False,
        'inputs':[{'path':str(p),'sha256':sha(p)}for p in inputs],
        'full_lyric_accuracy_verified':False,'whole_score_perfect_support_verified':False}
    (output/'audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');return result
