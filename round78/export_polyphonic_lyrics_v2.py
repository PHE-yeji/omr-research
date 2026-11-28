"""Use chronological source matching and attach lyrics to new source-recovered notes."""
import copy
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
import cv2
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'round77'),str(ROOT/'round76'),str(ROOT/'round75'),str(ROOT/'round73'),str(ROOT/'round72'),str(ROOT/'round73/copisteria-source/src'),str(ROOT/'round9'),str(ROOT.parent/'optimal-omr/scripts')]
from copisteria_lyrics_source_order import plan
from source_lyric_characters import characters
from source_glyph_groups import glyph_groups
from xml_events import analyze
from run_checks import schema
from lxml import etree

load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def export(work,page,output):
    output=Path(output);assert not output.exists();folder=f'{work}/page-{page:02}'
    case=ROOT/'round73/copisteria-first-v1'/folder;pitch=ROOT/'round74/source-pitch-candidates-v1'/folder/'candidate.musicxml'
    base=ROOT/'round78/final-candidates-v1'/folder/'candidate.musicxml'
    rowsfile=ROOT/'round78/tight-rows-v1'/folder/'rows.json';data=load(rowsfile)
    gray=cv2.imread(str(case/'source.png'),0);assert sha(case/'source.png')==data['source']['sha256']
    p=plan(case,pitch,rowsfile);recovery=load(ROOT/'round78/music-recovery-v1'/folder/'audit.json')
    root=ET.parse(base).getroot();original=copy.deepcopy(root);notes=list(root.iter('note'))
    native_count=len(list(ET.parse(pitch).getroot().iter('note')))
    removed={int(i)for i,r in load(ROOT/'round74/combined-candidates-v2'/folder/'audit.json')['synthetic_tail_changes'].items()if r['remove']}
    native_to_old={ordinal:i for i,ordinal in enumerate(i for i in range(native_count)if i not in removed)}
    old_to_new={r['old_ordinal']:r['new_ordinal']for r in recovery['lineage']if r['old_ordinal']is not None}
    chars={};rowparts={};rowverses={};additions=[];review=[];conflicts=[]
    for row in data['rows']:
        gg=glyph_groups(gray,row)
        for c in characters(row):
            g=c.get('source_glyph_proof')
            if g and any(all(actual[k]==g[k]for k in ['box','ink_pixels','height','width'])for actual in gg):
                chars[row['row_id'],c['text'],json.dumps(c['box'])]=c
    for r in p['proposals']:
        rid=r['source_row_id'];rowparts.setdefault(rid,set()).add(r['role']['part']);rowverses.setdefault(rid,set()).add(r['verse'])
    proposals=[]
    for r in p['proposals']:
        if r['note_ordinal_with_rests']not in native_to_old:continue
        new=old_to_new[native_to_old[r['note_ordinal_with_rests']]]
        proposals.append({**r,'new_note_ordinal':new})
    for insertion in recovery['insertions']:
        source=insertion['proposal'];x,y=source['independent_head']['center'];options=[]
        for row in data['rows']:
            rid=row['row_id']
            if row['staff_index']!=source['physical_staff']or rowparts.get(rid)!={source['part']}or len(rowverses.get(rid,set()))!=1:continue
            eligible=[c for key,c in chars.items()if key[0]==rid and c['confidence']>=.85 and abs(c['x']-x)<.45*row['unit']]
            if len(eligible)==1:options.append((row,eligible[0]))
        if len(options)!=1:
            review.append({'insertion':insertion,'reason':'source_recovered_note_requires_unique_printed_syllable'});continue
        row,c=options[0];rid=row['row_id'];verse=next(iter(rowverses[rid]))
        identity=json.dumps([sha(case/'source.png'),rid,c['box'],source['independent_head_id'],verse],sort_keys=True)
        proposals.append({'id':'source-recovered-note-lyric-'+hashlib.sha256(identity.encode()).hexdigest()[:20],
            'text':c['syllable_text'],'source_box':c['box'],'source_row_id':rid,'verse':verse,
            'note_ordinal_with_rests':None,'new_note_ordinal':insertion['new_note_ordinal'],
            'note':{'x':x,'part':source['part'],'source_independent_head_id':source['independent_head_id']},
            'source_recovery_proof':source,'ocr_confidence':c['confidence'],'source_text_independently_verified':False})
    for r in proposals:
        c=chars.get((r['source_row_id'],r['text'][:1],json.dumps(r['source_box'])))
        if c is None:continue
        g=c['source_glyph_proof']
        if g['height']/g['width']<.25 and not c.get('source_horizontal_text_support'):continue
        node=notes[r['new_note_ordinal']]
        existing=[l for l in node.findall('lyric')if l.get('number','1')==r['verse']]
        if existing:
            if existing[0].findtext('text')!=r['text']:conflicts.append({'proposal':r,'existing_text':existing[0].findtext('text')})
            continue
        lyric=ET.SubElement(node,'lyric',{'id':r['id'],'number':r['verse'],'placement':'below'})
        ET.SubElement(lyric,'syllabic').text='single';ET.SubElement(lyric,'text').text=r['text']
        additions.append({**r,'source_glyph_proof':g,'source_cross_view_support':c.get('source_cross_view_support'),
            'existing_voice_ids_and_all_actual_music_events_preserved':True})
    output.mkdir(parents=True);file=output/'candidate.musicxml';ET.ElementTree(root).write(file,encoding='utf-8',xml_declaration=True)
    schema().assertValid(etree.parse(str(file)));assert analyze(base)==analyze(file)
    restore=copy.deepcopy(root);added={r['id']for r in additions}
    for node in restore.iter('note'):
        for lyric in node.findall('lyric'):
            if lyric.get('id')in added:node.remove(lyric)
    assert ET.tostring(restore)==ET.tostring(original)
    inputs=[case/'source.png',pitch,base,base.with_name('audit.json'),rowsfile]
    audit={'candidate':str(file.resolve()),'candidate_sha256':sha(file),'plan':p,'additions':additions,
        'review':review,'conflicts':conflicts,'all_original_music_and_lyric_nodes_exact':True,'schema_valid':True,
        'inputs':[{'path':str(f),'sha256':sha(f)}for f in inputs],'reference_used':False,
        'whole_score_perfect_support_verified':False,'full_lyric_accuracy_verified':False}
    (output/'audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf-8');return audit
