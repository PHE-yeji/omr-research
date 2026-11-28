"""Independently verify full28 source maps, music and exact prior lyric retention."""
import argparse
import copy
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
import cv2
import numpy as np

ROOT=Path(__file__).resolve().parents[1];ROUND=ROOT/'round77'
sys.path[:0]=[str(ROOT/'round9'),str(ROOT.parent/'optimal-omr/scripts')]
from run_checks import schema
from lxml import etree
from xml_events import analyze

load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main(before_browser=False):
    manifests=[ROOT/'round71/stack-final-frozen-v1.json',ROOT/'round72/homr-first-v1-seal.json',ROOT/'round72/ocr-v4-first-seal.json',
        ROOT/'round73/copisteria-first-v1-seal.json',ROOT/'round75/checkpoint-files-v4.json',
        ROOT/'round76/checkpoint-files-v3.json',ROUND/'frozen-before-next-source-transcription-v1.json']
    for folder in ['server-rows-v1','cross-view-rows-v1','cross-view-rows-v2','final-candidates-v1','final-candidates-v2']:
        manifests.append(ROUND/folder/'frozen-inputs.json')
    counts={}
    for file in manifests:
        d=load(file);rows=d if isinstance(d,list)else d['files']
        for r in rows:assert sha(r['path'])==r['sha256'],r['path']
        counts[str(file)]=len(rows)
    for work in load(ROOT/'round72/source-inventory.json')['works']:
        assert sha(work['local_copy'])==sha(work['resolved_same_filename_source'])==work['sha256']
    server=load(ROUND/'server-rows-v1/results.json');assert len(server['pages'])==28 and server['rows']==184
    maps=0
    for page in server['pages']:
        d=load(page['rows_path']);assert sha(page['rows_path'])==page['rows_sha256']
        assert sha(d['model_path'])==d['model_sha256']
        assert sha(d['source']['image'])==d['source']['sha256'];gray=cv2.imread(d['source']['image'],0)
        for row in d['rows']:
            xa,ya,xb,yb=row['box'];crop=gray[ya:yb,xa:xb]
            columns=np.load(row['spacing_view']['pixel_map'])
            assert np.all(np.diff(columns)>0)and columns[0]>=0 and columns[-1]<crop.shape[1]
            actual=cv2.imread(row['spacing_view']['view'],0)
            assert np.array_equal(actual,crop[:,columns])
            keep=np.zeros(crop.shape[1],dtype=bool);keep[columns]=True
            assert np.all(crop[:,~keep]==255);maps+=1
    assert maps==184
    pages=[];records=load(ROUND/'final-candidates-v2/results.json')['pages'];assert len(records)==28
    for page in records:
        work,index=page['work'],page['page'];folder=f'{work}/page-{index:02}'
        base=ROOT/'round76/final-candidates-v3'/folder/'candidate.musicxml';final=Path(page['candidate'])
        assert sha(final)==page['candidate_sha256'];audit=load(final.with_name('audit.json'))
        for r in audit['inputs']:assert sha(r['path'])==r['sha256'],r['path']
        assert analyze(base)==analyze(final)
        old=ET.parse(base).getroot();new=ET.parse(final).getroot()
        prior={l.get('id'):ET.tostring(l)for l in old.iter('lyric')};current={l.get('id'):ET.tostring(l)for l in new.iter('lyric')}
        assert all(current.get(k)==v for k,v in prior.items())
        ids={r['id']for r in audit['additions']};assert len(ids)==len(audit['additions'])
        assert set(current)-set(prior)==ids
        restored=copy.deepcopy(new)
        for note in restored.iter('note'):
            for lyric in note.findall('lyric'):
                if lyric.get('id')in ids:note.remove(lyric)
        assert ET.tostring(restored)==ET.tostring(old),'Unexpected non-addition XML change'
        schema().assertValid(etree.parse(str(final)))
        fresh=load(ROUND/'cross-view-rows-v2'/folder/'rows.json')
        gray=cv2.imread(fresh['source']['image'],0)
        for row in fresh['rows']:
            for removed in row['deferred_unowned_blank_dashes']:
                xa,ya,xb,yb=removed['source_box_checked'];assert np.all(gray[ya:yb,xa:xb]==255)
        pages.append({'work':work,'page':index,'pitched_notes':len(list(new.iter('pitch'))),
            'previous_lyrics':len(prior),'new_lyric_candidates':len(ids),'lyric_candidates':len(current),
            'all_previous_lyrics_exact':True,'all_music_nodes_clocks_ties_slurs_and_other_xml_exact':True,
            'schema_valid':True,'whole_source_accuracy_verified':False})
    controls={}
    for name in ['parenthesis-controls-v2','performer-label-controls-v1','tie-stop-lyric-controls-v1',
        'cross-view-controls-v1','parenthesis-attack-controls-v3','final-lyrics-controls-v1','blank-dash-controls-v1']:
        d=load(ROUND/name/'results.json');assert d['all_passed'];controls[name]=len(d['checks'])
    for name in ['parenthesis-red-v1','performer-label-red-v1','tie-stop-lyric-red-v1','cross-view-red-v1',
        'parenthesis-attack-red-v1','final-lyrics-red-v1','blank-dash-red-v1']:
        assert not load(ROUND/name/'results.json')['all_passed']
    evaluation=load(ROUND/'lyric-evaluation-v2.json')
    expected={'known45':(45,0,4),'expanded132':(132,1,13),'additional':(86,8,11)}
    for name,(chars,edits,exact)in expected.items():
        d=evaluation[name]
        assert(d['reference_characters'],d['new_actual_export_edits'],d['new_exact_rows'])==(chars,edits,exact)
        for row in d['rows']:assert sha(row['candidate'])==row['candidate_sha256']
    negatives=[r for r in evaluation['additional']['rows']if r.get('negative_role')]
    assert len(negatives)==3 and all(r['new_actual_export']==''for r in negatives)
    render=load(ROUND/'final-render-v2/results.json')['pages']
    assert len(render)==28 and all(p['loaded']for p in render)
    for page in render:
        assert sha(page['source_candidate'])==page['source_candidate_sha256']
        for r in page['files']:assert sha(r['path'])==r['sha256']
    browser=False
    if not before_browser:
        d=load(ROUND/'report-preview-verification-v2.json')
        assert d['articles']==28 and d['images']==56
        assert not any(d[k]for k in ['missingFiles','brokenImages','overflow','mobileOverflow']);browser=True
    result={'date':'2026-11-25','pages':pages,'preserved_manifests':counts,'original_pdfs_unchanged':4,
        'old292_owning_inputs_unchanged':True,'server_source_rows':184,'exact_server_pixel_maps':maps,
        'all28_music_and_prior_lyric_node_preservation_verified':True,
        'pitched_notes_preserved':sum(p['pitched_notes']for p in pages),
        'previous_lyrics_preserved':sum(p['previous_lyrics']for p in pages),
        'new_lyric_candidates':sum(p['new_lyric_candidates']for p in pages),
        'lyric_candidates':sum(p['lyric_candidates']for p in pages),
        'known45_edits':0,'expanded132_edits':1,'additional86_edits':8,'additional_negative_roles_correct':3,
        'controls':controls,'rendered_pages':sum(r['rendered_pages']for r in render),'browser_verified':browser,
        'whole_score_perfect_support_verified':False,'full_lyric_accuracy_verified':False,
        'all_original_requirements_met':False,'general_goal_complete':False}
    assert result['pitched_notes_preserved']==7171 and result['previous_lyrics_preserved']==1166
    assert result['new_lyric_candidates']==24 and result['lyric_candidates']==1190
    (ROUND/'checkpoint-verification-v2.json').write_text(json.dumps(result,indent=2))
    print(json.dumps({k:v for k,v in result.items()if k not in ['pages','preserved_manifests']},indent=2))

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--before-browser',action='store_true');a=ap.parse_args();main(a.before_browser)
