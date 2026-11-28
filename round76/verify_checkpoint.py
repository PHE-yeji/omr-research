"""Verify every original XML node and all owning evidence across all28 pages."""
import argparse
import copy
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
import cv2

ROOT=Path(__file__).resolve().parents[1];ROUND=ROOT/'round76'
sys.path[:0]=[str(ROOT/'round9'),str(ROOT.parent/'optimal-omr/scripts')]
from xml_events import analyze
from run_checks import schema
from lxml import etree

load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def verify_stage(before,after,additions=(),corrections=()):
    old=ET.parse(before).getroot();new=ET.parse(after).getroot()
    assert analyze(before)==analyze(after),(before,after)
    old_lyrics={l.get('id'):l for l in old.iter('lyric')}
    new_lyrics={l.get('id'):l for l in new.iter('lyric')}
    added={r['id']for r in additions};assert len(added)==len(additions)
    assert set(new_lyrics)==set(old_lyrics)|added
    assert set(new_lyrics)-set(old_lyrics)==added
    corrections={r['lyric_id']:r for r in corrections}
    for lid,node in old_lyrics.items():
        if lid not in corrections:
            assert ET.tostring(node)==ET.tostring(new_lyrics[lid])
        else:
            c=corrections[lid];assert node.findtext('text')==c['old_text']
            assert new_lyrics[lid].findtext('text')==c['new_text']
    restored=copy.deepcopy(new)
    for note in restored.iter('note'):
        for lyric in note.findall('lyric'):
            lid=lyric.get('id')
            if lid in added:note.remove(lyric)
            elif lid in corrections:lyric.find('text').text=corrections[lid]['old_text']
    assert ET.tostring(restored)==ET.tostring(old),'Non-authorized XML field change'

def main(before_browser=False):
    paths=[ROOT/'round71/stack-final-frozen-v1.json',ROOT/'round72/homr-first-v1-seal.json',ROOT/'round72/ocr-v4-first-seal.json',
        ROOT/'round73/copisteria-first-v1-seal.json',ROOT/'round74/combined-candidates-v2/frozen-inputs.json',
        ROOT/'round75/checkpoint-files-v4.json',ROUND/'frozen-before-expanded-lyric-transcription-v1.json']
    for name in ['corroborated-rows-v1','repeated-glyph-rows-v1','source-enriched-rows-v1','lyric-additions-v1',
                 'lyric-additions-v3','final-candidates-v1','final-candidates-v2','final-candidates-v3']:
        paths.append(ROUND/name/'frozen-inputs.json')
    preserved={}
    for file in paths:
        data=load(file);rows=data if isinstance(data,list)else data['files']
        for row in rows:assert sha(row['path'])==row['sha256'],row['path']
        preserved[str(file)]=len(rows)
    for work in load(ROOT/'round72/source-inventory.json')['works']:
        assert sha(work['local_copy'])==sha(work['resolved_same_filename_source'])==work['sha256']
    records=load(ROUND/'final-candidates-v3/results.json')['pages'];assert len(records)==28
    pages=[];co_count=0;repeat_count=0;one_count=0
    for page in records:
        work,index=page['work'],page['page'];folder=f'{work}/page-{index:02}'
        source=load(ROUND/'source-enriched-rows-v1'/folder/'rows.json')
        assert sha(source['source']['image'])==source['source']['sha256']
        corroborated=load(ROUND/'corroborated-rows-v1'/folder/'rows.json')['rows']
        bound=load(ROOT/'round75/spacing-rows-v3'/folder/'rows.json')['rows']
        assert len(bound)==len(corroborated)==len(source['rows'])
        for old,row in zip(bound,corroborated):
            original=[c for s in old['segments']for c in s['characters']]
            changed=[c for s in row['segments']for c in s['characters']]
            assert [(c['text'],c['box'])for c in original]==[(c['text'],c['box'])for c in changed]
            for a,b in zip(original,changed):
                if a['confidence']!=b['confidence']:
                    proof=b['source_ocr_corroboration'];co_count+=1
                    assert a['confidence']==proof['packed_score']
                    assert b['confidence']==min(proof['original_v4']['score'],proof['original_v5']['score'])
                    assert proof['original_v4']['text']==proof['original_v5']['text']==b['text']
        repeated=load(ROUND/'repeated-glyph-rows-v1'/folder/'plan.json')
        assert not repeated['reference_used'];repeat_count+=len(repeated['proposals'])
        for row in source['rows']:
            one_count+=len(row['source_literal_one_support'])
            for s in row['segments']:
                for char in s['characters']:
                    if char.get('source_repeat_match'):
                        assert char['confidence']==0
                        p=char['source_repeat_match'];assert p['shape_score']['normalized_iou']>=.55
                        assert p['template']['text']==p['template']['other_model']['text']==char['text']
                        assert p['shape_score']['symmetric_p95_distance_pixels']<=1.5
        base=ROOT/'round75/lyric-additions-v4'/folder/'candidate.musicxml';before=base
        added_all=[];corrections_all=[]
        for stage in ['lyric-additions-v1','lyric-additions-v3','final-candidates-v1','final-candidates-v2','final-candidates-v3']:
            after=ROUND/stage/folder/'candidate.musicxml';audit=load(after.with_name('audit.json'))
            assert sha(after)==audit['candidate_sha256']
            for r in audit.get('all_inputs',audit.get('inputs',[])):
                assert sha(r['path'])==r['sha256'],r['path']
            additions=audit.get('additions',[]);corrections=audit.get('lyric_text_corrections',[])
            verify_stage(before,after,additions,corrections)
            added_all.extend(additions);corrections_all.extend(corrections);before=after
        final=Path(page['candidate']);assert final==before and sha(final)==page['candidate_sha256']
        verify_stage(base,final,added_all,corrections_all)
        tree=ET.parse(final).getroot();schema().assertValid(etree.parse(str(final)))
        pages.append({'work':work,'page':index,'pitched_notes':len(list(tree.iter('pitch'))),
            'lyrics':len(list(tree.iter('lyric'))),'new_lyric_candidates':len(added_all),
            'source_bound_text_corrections':len(corrections_all),'all_actual_music_events_exact':True,
            'all_other_xml_nodes_and_fields_exact':True,'all_previous_lyric_nodes_retained':True,
            'schema_valid':True,'whole_source_accuracy_verified':False})
    controls={}
    for name in ['corroboration-controls-v1','repeat-glyph-controls-v2','repeat-export-controls-v2',
        'literal-one-controls-v1','reclassified-dash-controls-v1','centered-lyric-controls-v2','repeated-punctuation-controls-v1']:
        d=load(ROUND/name/'results.json');assert d['all_passed'];controls[name]=len(d['checks'])
    for name in ['corroboration-red-v1','repeat-glyph-red-v1','repeat-export-red-v1','literal-one-red-v1',
        'reclassified-dash-red-v1','centered-lyric-red-v1','repeated-punctuation-red-v1']:
        assert not load(ROUND/name/'results.json')['all_passed']
    known=load(ROUND/'lyric-export-evaluation-v3.json');expanded=load(ROUND/'expanded-lyric-evaluation-v1.json')
    assert known['reference_characters']==45 and known['new_actual_export_edits']==0 and known['new_exact_rows']==4
    assert expanded['reference_characters']==132 and expanded['new_actual_export_edits']==7 and expanded['new_exact_rows']==8
    for case in known['rows']+expanded['rows']:assert sha(case['candidate'])==case['candidate_sha256']
    rendered=load(ROUND/'final-render-v3/results.json')['pages']
    assert len(rendered)==28 and all(r['loaded']for r in rendered)
    for row in rendered:
        assert sha(row['source_candidate'])==row['source_candidate_sha256']
        for item in row['files']:assert sha(item['path'])==item['sha256']
    browser=False
    if not before_browser:
        b=load(ROUND/'report-preview-verification-v3.json')
        assert b['articles']==28 and b['images']==56
        assert not any(b[k]for k in ['missingFiles','brokenImages','overflow','mobileOverflow']);browser=True
    result={'date':'2026-11-25','pages':pages,'preserved_manifests':preserved,'original_pdfs_unchanged':4,
        'all28_candidates_verified_for_preservation':True,'old_292_owning_inputs_unchanged':True,
        'same_glyph_corroborations':co_count,'source_repeat_hypotheses':repeat_count,'source_literal_one_hypotheses':one_count,
        'pitched_notes_preserved':sum(p['pitched_notes']for p in pages),'lyric_candidates':sum(p['lyrics']for p in pages),
        'added_lyric_candidates':sum(p['new_lyric_candidates']for p in pages),
        'source_bound_text_corrections':sum(p['source_bound_text_corrections']for p in pages),
        'known_lyric_control_characters':45,'known_lyric_control_edits':0,'known_lyric_control_exact_rows':4,
        'expanded_lyric_control_characters':132,'expanded_lyric_control_edits':7,'expanded_lyric_control_exact_rows':8,
        'expanded_lyric_control_rows':14,'controls':controls,'rendered_pages':sum(r['rendered_pages']for r in rendered),
        'browser_verified':browser,'whole_score_perfect_support_verified':False,
        'full_lyric_accuracy_verified':False,'all_original_requirements_met':False,'general_goal_complete':False}
    assert result['pitched_notes_preserved']==7171 and result['lyric_candidates']==1166
    assert result['added_lyric_candidates']==12 and result['source_bound_text_corrections']==2
    (ROUND/'checkpoint-verification-v3.json').write_text(json.dumps(result,indent=2))
    print(json.dumps({k:v for k,v in result.items()if k not in ['pages','preserved_manifests']},indent=2))

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--before-browser',action='store_true');a=ap.parse_args();main(a.before_browser)
