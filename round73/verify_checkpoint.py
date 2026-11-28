"""Check the full observed scope while refusing whole-score success claims."""
import copy
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
ROUND=ROOT/'round73'
sys.path[:0]=[str(ROOT/'round9'),str(ROOT.parent/'optimal-omr/scripts')]
from run_checks import schema
from lxml import etree
from xml_events import analyze
from test_pitch_export_preservation import canonical

load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    records={}
    for path in [ROOT/'round71/stack-final-frozen-v1.json',
                 ROOT/'round72/homr-first-v1-seal.json',ROOT/'round72/ocr-v4-first-seal.json',
                 ROUND/'copisteria-first-v1-seal.json',
                 ROUND/'copisteria-lyric-candidates-v2/frozen-inputs.json']:
        data=load(path);rows=data if isinstance(data,list)else data['files']
        assert all(sha(r['path'])==r['sha256']for r in rows),str(path)
        records[str(path)]=len(rows)
    sources=load(ROOT/'round72/source-inventory.json')['works']
    assert len(sources)==4
    assert all(sha(r['local_copy'])==r['sha256'] and sha(r['resolved_same_filename_source'])==r['sha256']for r in sources)
    first=load(ROUND/'copisteria-first-v1/results.json')['pages']
    pitch=load(ROUND/'source-pitch-candidates-v2/results.json')['pages']
    lyrics=load(ROUND/'copisteria-lyric-candidates-v2/results.json')['pages']
    assert len(first)==len(pitch)==len(lyrics)==28
    assert all(r['completed']for r in first+pitch+lyrics)
    verified=[]
    for base,p,l in zip(first,pitch,lyrics):
        assert(base['work'],base['page'])==(p['work'],p['page'])==(l['work'],l['page'])
        assert sha(base['candidate'])==base['candidate_sha256']
        assert sha(p['candidate'])==p['candidate_sha256']
        assert sha(l['candidate'])==l['candidate_sha256']
        original=ET.parse(base['candidate']).getroot();corrected=ET.parse(p['candidate']).getroot()
        assert canonical(original)==canonical(corrected)
        old=analyze(Path(base['candidate']))[1];new=analyze(Path(p['candidate']))[1]
        invariant=lambda e:{k:v for k,v in e.items()if k not in ['step','alter','octave','accidental']}
        assert list(map(invariant,old))==list(map(invariant,new))
        audit=load(Path(p['candidate']).with_name('audit.json'))
        plan=audit['plan'];sid={c['symbol_index']for c in plan['changes']}
        provenance=load(ROUND/f'source-provenance-v1/{p["work"]}/page-{p["page"]:02}/provenance.json')['notes']
        actual_changes=[]
        for i,(a,b)in enumerate(zip(old,new)):
            if a!=b:
                assert provenance[i]['proof']['symbol_index'] in sid
                actual_changes.append(i)
        assert len(actual_changes)==p['changed_pitch_events']
        schema().assertValid(etree.parse(p['candidate']))
        schema().assertValid(etree.parse(l['candidate']))
        lyric_root=ET.parse(l['candidate']).getroot();nodes=0
        for n in lyric_root.iter('note'):
            for lyric in list(n.findall('lyric')):
                assert lyric.get('id','').startswith('source-copisteria-lyric-')
                n.remove(lyric);nodes+=1
        assert nodes==l['proposed_syllables']
        assert ET.tostring(lyric_root)==ET.tostring(corrected)
        assert analyze(Path(l['candidate']))==analyze(Path(p['candidate']))
        verified.append({'work':p['work'],'page':p['page'],'pitch_proposals':len(actual_changes),
            'all_slurs_ties_marks_clocks_counts_and_roles_preserved':True,
            'schema_valid':True,'candidate_lyrics':nodes,'lyric_reverse_restoration_exact':True,
            'full_source_accuracy_verified':False})
    checks={}
    for path in ['pitch-outliers-controls-v3/results.json','pitch-proof-guards-v1/results.json',
                 'layout-controls-v1/results.json','copisteria-lyrics-controls-v1/results.json',
                 'pitch-export-preservation-controls-v2/results.json']:
        d=load(ROUND/path);assert d['all_passed'];checks[path]=len(d['checks'])
    assert not load(ROUND/'pitch-export-preservation-red-v1/results.json')['all_passed']
    lanes=load(ROUND/'music-lane-evaluation-v3/results.json')['controls']
    assert len(lanes)==12 and all(r['full_equal']for r in lanes)
    bass=load(ROUND/'bass-lane-evaluation-v3/results.json')['controls']
    assert {r['engine']:r['strict_ordered_matches']for r in bass}=={
        'homr':17,'copisteria-first-v1':14,'source-pitch-candidates-v2':15}
    assert not next(r for r in bass if r['engine']=='source-pitch-candidates-v2')['full_equal']
    assert load(ROUND/'model-origin-verification.json')['matches_current_remote_models']
    render=load(ROUND/'lyric-render-v2/results.json')['pages'];assert len(render)==28 and all(r['loaded']for r in render)
    browser=load(ROUND/'report-preview-verification-v2.json')
    assert browser['articles']==28 and browser['images']==56 and not browser['missingFiles']and not browser['brokenImages']
    assert not browser['overflow']and not browser['mobileOverflow']
    result={'date':'2026-11-25','preserved_manifest_counts':records,'original_pdfs_unchanged':4,
            'all28_pages_checked':True,'pages':verified,'controls':checks,
            'changed_pitch_candidates':sum(p['pitch_proposals']for p in verified),
            'proposed_lyrics':sum(p['candidate_lyrics']for p in verified),
            'selected_four_vocal_lanes_events_exact_per_config':70,
            'selected_bass_lane_source_pitch_config_matches':15,'selected_bass_lane_expected':17,
            'rendered_pages':sum(r['rendered_pages']for r in render),
            'entire_score_accuracy_verified':False,'all_original_requirements_met':False,
            'whole_score_perfect_support_verified':False,'general_goal_complete':False}
    (ROUND/'checkpoint-verification-v2.json').write_text(json.dumps(result,indent=2))
    files=sorted(ROUND.glob('*.py'))+sorted(ROUND.glob('*reference-v*.json'))+[ROOT/'report-round73-v2.html']
    (ROUND/'checkpoint-files-v2.json').write_text(json.dumps([{'path':str(p),'sha256':sha(p)}for p in files],indent=2))
    print(json.dumps({k:v for k,v in result.items()if k not in ['pages','preserved_manifest_counts']},indent=2))

if __name__=='__main__':main()
