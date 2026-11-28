"""Verify full28 recovered note, original events, lyric additions and source maps."""
import argparse
import copy
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
import cv2
import numpy as np

ROOT=Path(__file__).resolve().parents[1];ROUND=ROOT/'round78'
sys.path[:0]=[str(ROOT/'round9'),str(ROOT.parent/'optimal-omr/scripts')]
from xml_events import analyze
from run_checks import schema
from lxml import etree

load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def canonical(node):
    node=copy.deepcopy(node)
    for child in node.iter():
        child.tail=None
        if child.text is not None and not child.text.strip():child.text=None
    return ET.tostring(node)

def additive(before,after,audit):
    old=ET.parse(before).getroot();new=ET.parse(after).getroot()
    assert analyze(before)==analyze(after)
    added={r['id']for r in audit['additions']};assert len(added)==len(audit['additions'])
    prior={l.get('id'):ET.tostring(l)for l in old.iter('lyric')}
    current={l.get('id'):ET.tostring(l)for l in new.iter('lyric')}
    assert set(current)-set(prior)==added and all(current[k]==v for k,v in prior.items())
    for note in new.iter('note'):
        for lyric in note.findall('lyric'):
            if lyric.get('id')in added:note.remove(lyric)
    assert ET.tostring(old)==ET.tostring(new),'Unexpected XML mutation'

def main(before_browser=False):
    manifests=[ROOT/'round71/stack-final-frozen-v1.json',ROOT/'round72/homr-first-v1-seal.json',ROOT/'round72/ocr-v4-first-seal.json',
        ROOT/'round73/copisteria-first-v1-seal.json',ROOT/'round76/checkpoint-files-v3.json',ROOT/'round77/checkpoint-files-v2.json',
        ROOT/'round77/frozen-before-next-source-transcription-v1.json']
    for f in ['music-recovery-v1','final-candidates-v1','tight-rows-v1','tight-rows-v2','final-candidates-v2','final-candidates-v3','final-candidates-v4']:
        manifests.append(ROUND/f/'frozen-inputs.json')
    preserved={}
    for file in manifests:
        data=load(file);rows=data if isinstance(data,list)else data['files']
        for r in rows:assert sha(r['path'])==r['sha256'],r['path']
        preserved[str(file)]=len(rows)
    for work in load(ROOT/'round72/source-inventory.json')['works']:
        assert sha(work['local_copy'])==sha(work['resolved_same_filename_source'])==work['sha256']
    # Recheck all new preprocessing maps, including each source crop's margins.
    pixel_maps=0
    for file in (ROUND/'tight-rows-v1').glob('*/page-*/row-*/view-*/row.json'):
        data=load(file);gray=cv2.imread(data['spacing_view']['source'],0)
        assert sha(data['spacing_view']['source'])==data['spacing_view']['source_sha256']
        xa,ya,xb,yb=data['box'];crop=gray[ya:yb,xa:xb]
        columns=np.load(data['spacing_view']['pixel_map']);assert np.all(np.diff(columns)>0)
        actual=cv2.imread(data['spacing_view']['view'],0)
        assert np.array_equal(actual,crop[:,columns]);keep=np.zeros(crop.shape[1],bool);keep[columns]=True
        assert np.all(crop[:,~keep]==255);pixel_maps+=1
    final=load(ROUND/'final-candidates-v4/results.json')['pages'];assert len(final)==28
    pages=[];insertions=0;new_lyrics=0;corrections=0
    for page in final:
        work,index=page['work'],page['page'];folder=f'{work}/page-{index:02}'
        base=ROOT/'round77/final-candidates-v2'/folder/'candidate.musicxml'
        music=ROUND/'music-recovery-v1'/folder/'candidate.musicxml';ma=load(music.with_name('audit.json'))
        assert sha(music)==ma['candidate_sha256']
        for item in ma['source_plan']['inputs']:assert sha(item['path'])==item['sha256']
        old=ET.parse(base).getroot();new=ET.parse(music).getroot()
        oldevents=analyze(base)[1];newevents=analyze(music)[1];newnodes=list(new.iter('note'))
        inserted={r['new_note_ordinal']for r in ma['insertions']}
        assert [e for i,e in enumerate(newevents)if i not in inserted]==oldevents
        assert [ET.tostring(n)for i,n in enumerate(newnodes)if i not in inserted]==[ET.tostring(n)for n in old.iter('note')]
        restore=copy.deepcopy(new)
        for r in ma['insertions']:
            p=r['proposal'];m=restore.findall('part')[p['part']-1].findall('measure')[p['measure']-1]
            at=p['forward_child_index'];child=list(m)[at]
            replacement=ET.fromstring(p['forward_xml']);replacement.tail=child.tail
            m.remove(child);m.insert(at,replacement)
            assert p['duration']=='1'and p['source_value']['type']=='quarter'and not p['source_value']['dots']
            assert p['source_clef']['accepted']and p['source_pitch']['residual']<.15
            assert p['independent_recognition_token']['rhythm']=='note_4'
        assert canonical(restore)==canonical(old)
        insertions+=len(inserted)
        one=ROUND/'final-candidates-v1'/folder/'candidate.musicxml';oa=load(one.with_name('audit.json'))
        three=ROUND/'final-candidates-v3'/folder/'candidate.musicxml';ta=load(three.with_name('audit.json'))
        additive(music,one,oa);additive(one,three,ta)
        added=oa['additions']+ta['additions'];new_lyrics+=len(added)
        for audit in [oa,ta]:
            for p in audit['inputs']:assert sha(p['path'])==p['sha256']
        target=Path(page['candidate']);audit=load(target.with_name('audit.json'))
        assert sha(target)==page['candidate_sha256']==audit['candidate_sha256']
        for item in audit['inputs']:assert sha(item['path'])==item['sha256']
        assert analyze(target)==analyze(three)
        actual=ET.parse(target).getroot();restored=copy.deepcopy(actual)
        byid={l.get('id'):l for l in restored.iter('lyric')}
        for correction in audit['lyric_text_corrections']:
            lyric=byid[correction['lyric_id']];assert lyric.findtext('text')==correction['new_text']
            lyric.find('text').text=correction['old_text']
        assert ET.tostring(restored)==ET.tostring(ET.parse(three).getroot())
        corrections+=len(audit['lyric_text_corrections'])
        schema().assertValid(etree.parse(str(target)))
        pages.append({'work':work,'page':index,'pitched_notes':len(list(actual.iter('pitch'))),
            'source_note_insertions':len(inserted),'new_lyric_candidates':len(added),'lyric_nodes':len(list(actual.iter('lyric'))),
            'punctuation_owner_corrections':len(audit['lyric_text_corrections']),
            'all_previous_note_nodes_and_event_times_exact':True,'other_xml_fields_exact':True,
            'schema_valid':True,'whole_source_accuracy_verified':False})
    assert insertions==1 and new_lyrics==19 and corrections==1
    assert sum(r['pitched_notes']for r in pages)==7172 and sum(r['lyric_nodes']for r in pages)==1209
    controls={}
    for name in ['polyphonic-order-controls-v1','missing-quarter-controls-v1','quarter-export-controls-v2',
        'tight-band-controls-v2','shared-dash-controls-v1','punctuation-owner-controls-v1']:
        d=load(ROUND/name/'results.json');assert d['all_passed'];controls[name]=len(d['checks'])
    for name in ['polyphonic-order-red-v1','missing-quarter-red-v1','quarter-export-red-v1','tight-band-red-v1',
                 'shared-dash-red-v1','punctuation-owner-red-v1']:
        assert not load(ROUND/name/'results.json')['all_passed']
    lyrics=load(ROUND/'lyric-evaluation-v4.json')
    for key,expected in [('known45',(45,0,4)),('expanded132',(132,1,13)),('additional',(86,0,15))]:
        data=lyrics[key];assert(data['reference_characters'],data['new_actual_export_edits'],data['new_exact_rows'])==expected
        for row in data['rows']:assert sha(row['candidate'])==row['candidate_sha256']
    midi=load(ROUND/'recovered-bass-import-midi-v4/results.json')
    assert sha(midi['candidate'])==midi['candidate_sha256']
    assert midi['source_bar_matches']==midi['source_bar_expected']==4
    assert midi['music21_actual_full_file_import_equal']and midi['actual_candidate_midi_equals_independent_reference']
    coverage=load(ROUND/'source-head-coverage-v2/results.json')
    assert coverage['pages_scanned']==28 and coverage['unowned_review_candidates']==211
    assert coverage['strong_filled_head_and_stem_reviews']==31
    for page in coverage['pages']:
        d=load(page['audit']);assert sha(page['audit'])==page['audit_sha256']
        assert all(sha(r['path'])==r['sha256']for r in d['inputs'])
    rendered=load(ROUND/'final-render-v4/results.json')['pages'];assert len(rendered)==28 and all(p['loaded']for p in rendered)
    for page in rendered:
        assert sha(page['source_candidate'])==page['source_candidate_sha256']
        assert all(sha(p['path'])==p['sha256']for p in page['files'])
    browser=False
    if not before_browser:
        d=load(ROUND/'report-preview-verification-v4.json')
        assert d['articles']==28 and d['images']==56
        assert not any(d[k]for k in ['brokenImages','missingFiles','overflow','mobileOverflow']);browser=True
    result={'date':'2026-11-25','pages':pages,'preserved_manifests':preserved,'original_pdfs_unchanged':4,
        'old292_owning_inputs_unchanged':True,'all28_original_note_nodes_and_events_preserved':True,
        'new_source_notes':insertions,'original_pitched_notes':7171,'final_pitched_notes':7172,
        'new_lyric_candidates':new_lyrics,'final_lyric_nodes':1209,'source_punctuation_owner_corrections':corrections,
        'new_tight_crop_pixel_maps_verified':pixel_maps,'known45_lyric_edits':0,'expanded132_lyric_edits':1,
        'additional86_lyric_edits':0,'recovered_bass_bar_source_notes_exact':4,
        'music21_actual_import_and_independent_reference_midi_equal':True,
        'independent_unowned_head_reviews':211,'strong_filled_head_and_stem_reviews':31,
        'these_are_not_verified_omission_counts':True,'controls':controls,
        'rendered_pages':sum(p['rendered_pages']for p in rendered),'browser_verified':browser,
        'whole_score_perfect_support_verified':False,'full_source_completeness_verified':False,
        'full_lyric_accuracy_verified':False,'all_original_requirements_met':False,'general_goal_complete':False}
    (ROUND/'checkpoint-verification-v4.json').write_text(json.dumps(result,indent=2))
    print(json.dumps({k:v for k,v in result.items()if k not in ['pages','preserved_manifests']},indent=2))

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--before-browser',action='store_true');a=ap.parse_args();main(a.before_browser)
