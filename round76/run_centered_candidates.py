"""All28 pages use the same parenthesized-beam source rule."""
import hashlib
import json
from pathlib import Path
from export_centered_lyrics import export

ROOT=Path(__file__).resolve().parents[1];ROUND=ROOT/'round76'
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

if __name__=='__main__':
    out=ROUND/'final-candidates-v2';out.mkdir(exist_ok=False)
    files=[Path(__file__).resolve(),ROUND/'export_centered_lyrics.py',ROUND/'source_centered_lyric.py',
        ROOT/'round74/source_crossstaff_clock.py',ROOT/'round74/source_stem_contacts.py']
    files+=list((ROUND/'final-candidates-v1').glob('*/page-*/candidate.musicxml'))
    files+=list((ROUND/'source-enriched-rows-v1').glob('*/page-*/rows.json'))
    frozen=[{'path':str(p),'sha256':sha(p)}for p in files]
    (out/'frozen-inputs.json').write_text(json.dumps(frozen,indent=2))
    records=[]
    for page in load(ROUND/'final-candidates-v1/results.json')['pages']:
        work,index=page['work'],page['page'];audit=export(work,index,out/work/f'page-{index:02}')
        record={**page,'candidate':audit['candidate'],'candidate_sha256':audit['candidate_sha256'],
            'new_candidates_after_round75':page['new_candidates_after_round75']+len(audit['additions']),
            'centered_lyric_additions':len(audit['additions'])}
        records.append(record);print(json.dumps(record),flush=True)
    assert all(sha(r['path'])==r['sha256']for r in frozen)
    result={'pages':records,'pages_scanned':len(records),'new_candidates':sum(r['new_candidates_after_round75']for r in records),
        'centered_lyric_additions':sum(r['centered_lyric_additions']for r in records),
        'lyric_text_corrections':sum(r['lyric_text_corrections']for r in records),
        'full_lyric_accuracy_verified':False,'whole_score_perfect_support_verified':False,'reference_used':False}
    (out/'results.json').write_text(json.dumps(result,indent=2))
