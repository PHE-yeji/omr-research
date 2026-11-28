"""Check every source pixel map and all28 actual candidate XML trees."""
import argparse
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
import cv2
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
ROUND=ROOT/'round75'
sys.path[:0]=[str(ROOT/'round9'),str(ROOT.parent/'optimal-omr/scripts')]
from run_checks import schema
from lxml import etree
from xml_events import analyze

load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main(before_browser=False):
    manifests=[ROOT/'round71/stack-final-frozen-v1.json',ROOT/'round72/homr-first-v1-seal.json',
        ROOT/'round72/ocr-v4-first-seal.json',ROOT/'round73/copisteria-first-v1-seal.json',
        ROOT/'round74/combined-candidates-v2/frozen-inputs.json',ROOT/'round74/checkpoint-files-v2.json',
        ROUND/'spacing-rows-v1/frozen-inputs.json',ROUND/'spacing-rows-v3/frozen-inputs.json',
        ROUND/'lyric-additions-v4/frozen-inputs.json']
    preserved={}
    for file in manifests:
        data=load(file);rows=data if isinstance(data,list)else data['files']
        for row in rows:assert sha(row['path'])==row['sha256'],row['path']
        preserved[str(file)]=len(rows)
    inventory=load(ROOT/'round72/source-inventory.json')['works']
    for work in inventory:
        assert sha(work['local_copy'])==sha(work['resolved_same_filename_source'])==work['sha256']
    maps=0;pages=[]
    records=load(ROUND/'lyric-additions-v4/results.json')['pages']
    assert len(records)==28
    for page in records:
        work,index=page['work'],page['page'];folder=f'{work}/page-{index:02}'
        raw=load(ROUND/'spacing-rows-v1'/folder/'rows.json')
        assert sha(raw['source']['image'])==raw['source']['sha256']
        gray=cv2.imread(raw['source']['image'],0)
        for row in raw['rows']:
            xa,ya,xb,yb=row['box'];crop=gray[ya:yb,xa:xb]
            columns=np.load(row['spacing_view']['pixel_map'])
            assert np.all(np.diff(columns)>0)and columns[0]>=0 and columns[-1]<crop.shape[1]
            transformed=cv2.imread(row['spacing_view']['view'],0)
            assert np.array_equal(transformed,crop[:,columns])
            keep=np.zeros(crop.shape[1],dtype=bool);keep[columns]=True
            assert np.all(crop[:,~keep]==255)
            maps+=1
        base=ROOT/'round74/combined-candidates-v2'/folder/'candidate.musicxml'
        target=Path(page['candidate']);assert sha(target)==page['candidate_sha256']
        audit=load(target.with_name('audit.json'))
        assert sha(target)==audit['candidate_sha256']
        assert all(sha(r['path'])==r['sha256']for r in audit['all_inputs'])
        before=ET.parse(base).getroot();after=ET.parse(target).getroot()
        assert analyze(base)==analyze(target)
        old={n.get('id'):ET.tostring(n)for n in before.iter('lyric')}
        current={n.get('id'):ET.tostring(n)for n in after.iter('lyric')}
        assert all(current.get(k)==v for k,v in old.items())
        added={r['id']:r for r in audit['additions']}
        assert len(current)==len(old)+len(added)
        assert set(current)-set(old)==set(added)
        for r in added.values():
            proof=r['source_glyph_proof']
            assert proof['height']/proof['width']>=.25
            assert not r['source_text_independently_verified']
            assert r['ocr_confidence']>=.85
            chord=r['note'].get('source_chord_attack')
            if chord:
                assert chord['root_note_ordinal']==r['note_ordinal_with_rests']
                assert chord['source_head_x_span_spaces']<=.45
        for note in after.iter('note'):
            for lyric in note.findall('lyric'):
                if lyric.get('id')in added:note.remove(lyric)
        assert ET.tostring(before)==ET.tostring(after),(work,index,'non-addition XML changed')
        schema().assertValid(etree.parse(str(target)))
        pages.append({'work':work,'page':index,'new_lyric_candidates':len(added),'previous_lyrics':len(old),
            'pitched_notes':len(list(before.iter('pitch'))),'horizontal_stroke_reviews':len(audit['horizontal_stroke_review']),
            'text_conflicts':len(audit['conflicts']),'every_original_music_and_lyric_node_exact':True,
            'all_actual_music_events_equal':True,'schema_valid':True,'whole_source_accuracy_verified':False})
    assert maps==184
    checks={}
    for name in ['spacing-controls-v3','spacing-position-controls-v3','punctuation-ownership-controls-v2',
                 'chord-lyric-controls-v2','horizontal-stroke-controls-v3']:
        result=load(ROUND/name/'results.json');assert result['all_passed']
        checks[name]=len(result['checks'])
    for name in ['spacing-red-v1','spacing-positions-red-v1','punctuation-ownership-red-v1',
                 'chord-lyric-red-v1','horizontal-stroke-red-v1']:
        assert not load(ROUND/name/'results.json')['all_passed']
    evaluation=load(ROUND/'lyric-export-evaluation-v4.json')
    assert evaluation['totals']['old_actual_export']==10
    assert evaluation['totals']['new_actual_export']==3
    assert evaluation['new_export_exact_rows']==1
    for row in evaluation['rows']:assert sha(row['candidate'])==row['candidate_sha256']
    rendered=load(ROUND/'final-render-v4/results.json')['pages']
    assert len(rendered)==28 and all(r['loaded']for r in rendered)
    for page in rendered:
        assert sha(page['source_candidate'])==page['source_candidate_sha256']
        for file in page['files']:assert sha(file['path'])==file['sha256']
    browser=None
    if not before_browser:
        browser=load(ROUND/'report-preview-verification-v4.json')
        assert browser['articles']==28 and browser['images']==56
        assert not any(browser[k]for k in ['missingFiles','brokenImages','overflow','mobileOverflow'])
    result={'date':'2026-11-25','pages':pages,'preserved_manifests':preserved,
        'original_pdfs_unchanged':4,'source_pixel_maps_exact':maps,'all28_candidates_verified':True,
        'pitched_native_notes_preserved':sum(p['pitched_notes']for p in pages),
        'previous_lyric_nodes_preserved':sum(p['previous_lyrics']for p in pages),
        'new_lyric_candidates':sum(p['new_lyric_candidates']for p in pages),
        'total_lyric_candidates':sum(p['previous_lyrics']+p['new_lyric_candidates']for p in pages),
        'horizontal_stroke_reviews':sum(p['horizontal_stroke_reviews']for p in pages),
        'text_conflicts':sum(p['text_conflicts']for p in pages),'controls':checks,
        'selected_actual_export_errors':3,'selected_actual_export_reference_characters':45,
        'known_development_control_not_full_score_accuracy':True,
        'rendered_pages':sum(r['rendered_pages']for r in rendered),'browser_verified':browser is not None,
        'whole_score_perfect_support_verified':False,'full_lyric_accuracy_verified':False,
        'all_original_requirements_met':False,'general_goal_complete':False}
    assert result['new_lyric_candidates']==103 and result['previous_lyric_nodes_preserved']==1051
    assert result['pitched_native_notes_preserved']==7171
    (ROUND/'checkpoint-verification-v4.json').write_text(json.dumps(result,indent=2))
    print(json.dumps({k:v for k,v in result.items()if k not in ['pages','preserved_manifests']},indent=2))

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--before-browser',action='store_true');args=ap.parse_args()
    main(args.before_browser)
