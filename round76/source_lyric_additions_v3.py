"""Add missing source-bound lyric candidates while retaining prior hypotheses.

Existing text disagreements, including dash/一 punctuation, are review items.
Source ink ownership establishes geometry, not a perfect text transcription.
"""
import copy
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
import cv2

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'round75'),str(ROOT/'round73'),str(ROOT/'round72'),str(ROOT/'round73/copisteria-source/src')]
from copisteria_lyrics_source_hypotheses import plan
from source_spacing_positions_v2 import refine_row
from source_lyric_corroboration import fuse_row
from source_repeated_glyph_v2 import plan as repeat_plan,apply as repeat_apply
from source_literal_one import annotate
from run_checks import schema
from lxml import etree
from xml_events import analyze

load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def export(work,page,output):
    output=Path(output);assert not output.exists()
    folder=f'{work}/page-{page:02}'
    case=ROOT/'round73/copisteria-first-v1'/folder
    pitch=ROOT/'round74/source-pitch-candidates-v1'/folder/'candidate.musicxml'
    base=ROOT/'round76/lyric-additions-v1'/folder/'candidate.musicxml'
    rows_path=ROOT/'round76/source-enriched-rows-v1'/folder/'rows.json'
    rows=load(rows_path);raw=load(ROOT/'round75/spacing-rows-v1'/folder/'rows.json')
    gray=cv2.imread(str(case/'source.png'),0)
    assert sha(case/'source.png')==rows['source']['sha256']
    # Recreate the ink binding from unchanged OCR and actual original pixels.
    old4=load(ROOT/'round72/lyric-rows-v4'/folder/'rows.json')['rows']
    old5=load(ROOT/'round72/lyric-rows-v5-server'/folder/'rows.json')['rows']
    fused=[fuse_row(refine_row(row,gray),gray,old4,old5)for row in raw['rows']]
    rp=repeat_plan(gray,fused,old5)
    assert rows['rows']==annotate(repeat_apply(fused,rp),gray,old5)
    p=plan(case,pitch,rows_path)
    original=ET.parse(base).getroot();root=copy.deepcopy(original)
    notes=list(root.iter('note'))
    clock=load(ROOT/'round74/combined-candidates-v2'/folder/'audit.json')
    removed={int(i)for i,r in clock['synthetic_tail_changes'].items()if r['remove']}
    old_count=len(list(ET.parse(pitch).getroot().iter('note')))
    retained=[i for i in range(old_count)if i not in removed]
    assert len(retained)==len(notes)
    by_ordinal=dict(zip(retained,notes))
    proof={}
    for row in rows['rows']:
        for s in row['segments']:
            for char in s['characters']:
                if char.get('source_glyph_proof'):
                    proof[row['row_id'],char['text'],json.dumps(char['box'])]=char['source_glyph_proof']
    additions=[];conflicts=[];same=0;horizontal=[]
    for proposal in p['proposals']:
        key=proposal['source_row_id'],proposal['text'][:1],json.dumps(proposal['source_box'])
        glyph=proof.get(key)
        if glyph is None:
            conflicts.append({'proposal':proposal,'reason':'no_recreated_original_glyph_owner'});continue
        note=by_ordinal[proposal['note_ordinal_with_rests']]
        existing=[n for n in note.findall('lyric')if n.get('number','1')==proposal['verse']]
        if existing:
            assert len(existing)==1
            old_text=existing[0].findtext('text')
            if old_text==proposal['text']:same+=1
            else:conflicts.append({'proposal':proposal,'existing_text':old_text,
                'reason':'text_or_punctuation_disagreement_retained_for_review'})
            continue
        if glyph['height']/glyph['width']<.25 and not proposal.get('source_horizontal_text_support'):
            horizontal.append({**proposal,'source_glyph_proof':glyph,
                'reason':'single_horizontal_source_does_not_distinguish_chinese_one_from_melisma_or_dash'})
            continue
        lyric=ET.SubElement(note,'lyric',{'id':proposal['id'],'number':proposal['verse'],'placement':'below'})
        ET.SubElement(lyric,'syllabic').text='single'
        ET.SubElement(lyric,'text').text=proposal['text']
        additions.append({**proposal,'source_glyph_proof':glyph})
    output.mkdir(parents=True)
    target=output/'candidate.musicxml'
    ET.ElementTree(root).write(target,encoding='utf-8',xml_declaration=True)
    schema().assertValid(etree.parse(str(target)))
    assert analyze(target)==analyze(base)
    restored=copy.deepcopy(root)
    added_ids={r['id']for r in additions}
    assert len(added_ids)==len(additions)
    for note in restored.iter('note'):
        for lyric in note.findall('lyric'):
            if lyric.get('id')in added_ids:note.remove(lyric)
    assert ET.tostring(restored)==ET.tostring(original)
    inputs=[case/'source.png',pitch,base,rows_path,ROOT/'round75/spacing-rows-v1'/folder/'rows.json',ROOT/'round72/lyric-rows-v4'/folder/'rows.json',ROOT/'round72/lyric-rows-v5-server'/folder/'rows.json']
    result={'candidate':str(target.resolve()),'candidate_sha256':sha(target),'additions':additions,
        'conflicts':conflicts,'horizontal_stroke_review':horizontal,'unchanged_matching_lyrics':same,'plan':p,
        'all_music_events_and_existing_lyrics_preserved':True,'schema_valid':True,
        'all_inputs':[{'path':str(f.resolve()),'sha256':sha(f)}for f in inputs],
        'reference_used':False,'full_lyric_accuracy_verified':False,'whole_score_perfect_support_verified':False}
    (output/'audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    return result
