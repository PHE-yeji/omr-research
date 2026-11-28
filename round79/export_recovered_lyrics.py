"""Attach unique printed source glyphs to recovered vocal attacks only."""
import copy
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'round78'),str(ROOT/'round77'),str(ROOT/'round76'),str(ROOT/'round75'),str(ROOT/'round73'),str(ROOT/'round72'),str(ROOT/'scripts'),str(ROOT/'round73/copisteria-source/src'),str(ROOT/'round9'),str(ROOT.parent/'optimal-omr/scripts')]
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
    case=ROOT/'round73/copisteria-first-v1'/folder;source=case/'source.png'
    pitch=ROOT/'round74/source-pitch-candidates-v1'/folder/'candidate.musicxml'
    base=ROOT/'round79/beam-candidates-v1'/folder/'candidate.musicxml'
    rowsfile=ROOT/'round78/tight-rows-v2'/folder/'rows.json';rows=load(rowsfile)
    assert rows['source']['sha256']==sha(source)
    owning=plan(case,pitch,rowsfile);recoveryfile=ROOT/'round79/music-recovery-v1'/folder/'audit.json';recovery=load(recoveryfile)
    root=ET.parse(base).getroot();original=copy.deepcopy(root);notes=list(root.iter('note'));existingids={n.get('id')for n in root.iter('lyric')}
    oldbindings=load(ROOT/'round74/lyric-candidates-v1'/folder/'audit.json')['plan']['proposals']
    for stage in ['round75/lyric-additions-v4','round76/lyric-additions-v1','round76/lyric-additions-v3','round76/final-candidates-v2','round77/final-candidates-v2','round78/final-candidates-v1','round78/final-candidates-v3']:
        oldbindings+=load(ROOT/stage/folder/'audit.json')['additions']
    used={(r['source_row_id'],json.dumps(r['source_box']))for r in oldbindings if r['id']in existingids}
    rowparts={};verses={};additions=[];review=[]
    for p in owning['proposals']:
        rid=p['source_row_id'];rowparts.setdefault(rid,set()).add(p['role']['part']);verses.setdefault(rid,set()).add(p['verse'])
    gray=cv2.imread(str(source),0)
    for insertion in recovery['insertions']:
        p=insertion['proposal'];x,y=p['independent_head']['center'];options=[]
        for row in rows['rows']:
            rid=row['row_id']
            if row['staff_index']!=p['physical_staff']or rowparts.get(rid)!={p['part']}or len(verses.get(rid,set()))!=1:continue
            groups=glyph_groups(gray,row)
            eligible=[]
            for c in characters(row):
                g=c.get('source_glyph_proof')
                if c['confidence']<.85 or abs(c['x']-x)>=.45*row['unit']or not g or (rid,json.dumps(c['box']))in used:continue
                if not any(all(actual[k]==g[k]for k in ['box','ink_pixels','height','width'])for actual in groups):continue
                if g['height']/g['width']<.25 and not c.get('source_horizontal_text_support'):continue
                eligible.append(c)
            if len(eligible)==1:options.append((row,eligible[0]))
        if len(options)!=1:
            review.append({'new_note_ordinal':insertion['new_note_ordinal'],'reason':'no_unique_unclaimed_source_glyph_at_recovered_vocal_attack'});continue
        row,c=options[0];verse=next(iter(verses[row['row_id']]));node=notes[insertion['new_note_ordinal']]
        if node.findall('lyric'):continue
        identity=json.dumps([sha(source),row['row_id'],c['box'],p['independent_head_id'],verse],sort_keys=True)
        identifier='source-recovered-note-lyric-'+hashlib.sha256(identity.encode()).hexdigest()[:20]
        l=ET.SubElement(node,'lyric',{'id':identifier,'number':verse,'placement':'below'});ET.SubElement(l,'syllabic').text='single';ET.SubElement(l,'text').text=c['syllable_text']
        additions.append({'id':identifier,'text':c['syllable_text'],'source_row_id':row['row_id'],'source_box':c['box'],'verse':verse,
            'new_note_ordinal':insertion['new_note_ordinal'],'note':{'x':x,'part':p['part']},'source_recovery':p,'source_glyph_proof':c['source_glyph_proof'],
            'ocr_confidence':c['confidence'],'reference_used':False})
        used.add((row['row_id'],json.dumps(c['box'])))
    output.mkdir(parents=True);file=output/'candidate.musicxml';ET.ElementTree(root).write(file,encoding='utf-8',xml_declaration=True)
    schema().assertValid(etree.parse(str(file)));assert analyze(base)==analyze(file)
    restored=copy.deepcopy(root);added={r['id']for r in additions}
    for n in restored.iter('note'):
        for l in n.findall('lyric'):
            if l.get('id')in added:n.remove(l)
    assert ET.tostring(restored)==ET.tostring(original)
    inputs=[source,pitch,base,base.with_name('audit.json'),rowsfile,recoveryfile]
    result={'candidate':str(file.resolve()),'candidate_sha256':sha(file),'additions':additions,'review':review,
        'all_previous_notes_beams_and_lyrics_exact':True,'schema_valid':True,'reference_used':False,
        'inputs':[{'path':str(p),'sha256':sha(p)}for p in inputs],
        'full_lyric_accuracy_verified':False,'whole_score_perfect_support_verified':False}
    (output/'audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');return result
