"""Verify observed local coverage while explicitly retaining failed acceptance."""
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
ROUND=ROOT/'round72'
sys.path[:0]=[str(ROOT/'round9'),str(ROOT.parent/'optimal-omr/scripts')]
from run_checks import schema
from lxml import etree
from xml_events import analyze

load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    unchanged={}
    for p in [ROOT/'round71/stack-final-frozen-v1.json',
              ROUND/'homr-first-v1-seal.json',ROUND/'ocr-v4-first-seal.json']:
        data=load(p)
        records=data if isinstance(data,list)else data['files']
        assert all(sha(r['path'])==r['sha256']for r in records),str(p)
        unchanged[p.name]=len(records)
    sources=load(ROUND/'source-inventory.json')['works']
    for r in sources:
        assert sha(r['local_copy'])==r['sha256']
        assert sha(r['resolved_same_filename_source'])==r['sha256']
    pages=load(ROUND/'page-inputs.json')
    assert len(pages)==28 and all(sha(r['image'])==r['sha256']for r in pages)
    candidates=load(ROUND/'lyric-candidates-expanded-v1/results.json')['pages']
    assert len(candidates)==28 and all(p['completed']for p in candidates)
    compared=[]
    for c in candidates:
        candidate=Path(c['candidate'])
        base=ROUND/f'normalized-first-v1/{c["work"]}/page-{c["page"]:02}/candidate.musicxml'
        assert sha(candidate)==c['candidate_sha256']
        schema().assertValid(etree.parse(str(candidate)))
        assert analyze(candidate)==analyze(base)
        root=ET.parse(candidate).getroot()
        count=0
        for n in root.iter('note'):
            for lyric in list(n.findall('lyric')):
                assert lyric.get('id','').startswith('source-lyric-')
                n.remove(lyric);count+=1
        assert ET.tostring(root)==ET.tostring(ET.parse(base).getroot())
        assert count==c['proposed_syllables']
        compared.append({'work':c['work'],'page':c['page'],'schema_valid':True,
                         'music_events_identical':True,'reverse_restoration_exact':True,
                         'candidate_lyrics':count})
    text=load(ROUND/'lyric-text-controls-v4.json')
    assert text['exact_rows']<text['reference_rows']
    crop=load(ROUND/'row-crop-controls-v4/results.json')
    assert not crop['passed']
    native=load(ROUND/'audiveris-runtable-regression-verification.json')
    assert sum(r['tests']for r in native['tests'])==25
    assert not any(r['failures']or r['errors']for r in native['tests'])
    assert load(ROUND/'audiveris-runtable-retry-v1/results.json')['exit_code']==0
    split=load(ROUND/'system-fragments-controls-v3/results.json')
    assert split['passed']and len(split['checks'])==16
    render=load(ROUND/'lyric-render-expanded-v1/results.json')['pages']
    assert len(render)==28 and all(p['loaded']for p in render)
    browser=load(ROUND/'report-preview-verification.json')
    assert browser['articles']==28 and browser['images']==56 and not browser['missingFiles']
    assert not browser['brokenImages']and not browser['mobileOverflow']
    files=sorted(ROUND.glob('*.py'))+[ROOT/'report-round72.html',ROUND/'lyric-text-reference-v1.json']
    frozen=[{'path':str(p),'sha256':sha(p)}for p in files]
    (ROUND/'checkpoint-files-v1.json').write_text(json.dumps(frozen,indent=2))
    result={'date':'2026-11-25','unchanged_seals':unchanged,'source_pdfs_unchanged':4,
            'source_pages_unchanged':28,'compared_pages':compared,
            'rendered_layout_pages':sum(p['rendered_pages']for p in render),
            'java_tests_passed':25,'fragment_controls_passed':16,
            'lyric_export_expanded_controls_passed':7,
            'source_lyric_control_rows_exact':text['exact_rows'],
            'source_lyric_control_rows_total':text['reference_rows'],
            'source_lyric_control_edits':text['total_edits'],
            'source_lyric_control_reference_characters':text['total_reference_characters'],
            'complete_row_acceptance_still_fails':True,
            'whole_score_perfect_support_verified':False,'general_goal_complete':False}
    assert load(ROUND/'lyric-export-expanded-controls-v1/results.json')['all_passed']
    (ROUND/'checkpoint-verification-v1.json').write_text(json.dumps(result,indent=2))
    print(json.dumps({k:v for k,v in result.items()if k!='compared_pages'},indent=2))

if __name__=='__main__':main()
