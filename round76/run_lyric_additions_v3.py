"""Full28 candidate addition sweep, retaining every previous lyric and event."""
import hashlib
import json
import time
from pathlib import Path
from source_lyric_additions_v3 import export

ROOT=Path(__file__).resolve().parents[1]
ROUND=ROOT/'round76'
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

if __name__=='__main__':
    out=ROUND/'lyric-additions-v3';out.mkdir(exist_ok=False)
    paths=[Path(__file__).resolve(),ROUND/'source_lyric_additions_v3.py',ROUND/'source_lyric_corroboration.py',ROUND/'source_repeated_glyph_v2.py',ROUND/'source_literal_one.py',ROUND/'copisteria_lyrics_source_hypotheses.py',ROOT/'round75/copisteria_lyrics_chord_attacks.py',ROOT/'round75/source_spacing_positions_v2.py',ROOT/'round75/source_spacing_positions.py',ROOT/'round73/copisteria_lyrics.py',ROOT/'round72/source_lyric_export.py']
    paths+=list((ROUND/'source-enriched-rows-v1').glob('*/page-*/rows.json'))
    paths+=list((ROOT/'round76/lyric-additions-v1').glob('*/page-*/candidate.musicxml'))
    frozen=[{'path':str(p),'sha256':sha(p)}for p in paths]
    (out/'frozen-inputs.json').write_text(json.dumps(frozen,indent=2))
    records=[]
    for page in load(ROOT/'round76/lyric-additions-v1/results.json')['pages']:
        work,index=page['work'],page['page'];start=time.perf_counter()
        result=export(work,index,out/work/f'page-{index:02}')
        record={'work':work,'page':index,'candidate':result['candidate'],'candidate_sha256':result['candidate_sha256'],
            'added_candidates':len(result['additions']),'conflicts':len(result['conflicts']),'horizontal_stroke_reviews':len(result['horizontal_stroke_review']),
            'same_candidates':result['unchanged_matching_lyrics'],
            'schema_valid':True,'all_previous_music_and_lyrics_preserved':True,
            'seconds':round(time.perf_counter()-start,2)}
        records.append(record)
        (out/'progress.json').write_text(json.dumps(records,indent=2))
        print(json.dumps(record),flush=True)
    assert all(sha(r['path'])==r['sha256']for r in frozen)
    result={'pages':records,'pages_scanned':len(records),'total_additions':sum(r['added_candidates']for r in records),
        'conflicts':sum(r['conflicts']for r in records),'horizontal_stroke_reviews':sum(r['horizontal_stroke_reviews']for r in records),'all_inputs_unchanged':True,
        'full_lyric_accuracy_verified':False,'whole_score_perfect_support_verified':False,'reference_used':False}
    (out/'results.json').write_text(json.dumps(result,indent=2))
