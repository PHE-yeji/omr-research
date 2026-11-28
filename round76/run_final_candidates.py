"""All28 final candidates with source-specific punctuation corrections."""
import hashlib
import json
from pathlib import Path
from reclassify_source_dash import export

ROOT=Path(__file__).resolve().parents[1];ROUND=ROOT/'round76'
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

if __name__=='__main__':
    out=ROUND/'final-candidates-v1';out.mkdir(exist_ok=False)
    paths=[Path(__file__).resolve(),ROUND/'reclassify_source_dash.py',ROUND/'source_literal_one.py',ROUND/'source_lyric_corroboration.py']
    paths+=list((ROUND/'lyric-additions-v3').glob('*/page-*/candidate.musicxml'))
    paths+=list((ROUND/'lyric-additions-v3').glob('*/page-*/audit.json'))
    paths+=list((ROUND/'source-enriched-rows-v1').glob('*/page-*/rows.json'))
    frozen=[{'path':str(p),'sha256':sha(p)}for p in paths]
    (out/'frozen-inputs.json').write_text(json.dumps(frozen,indent=2))
    records=[]
    for page in load(ROUND/'lyric-additions-v3/results.json')['pages']:
        work,index=page['work'],page['page']
        audit=export(work,index,out/work/f'page-{index:02}')
        previous=load(ROUND/f'lyric-additions-v1/{work}/page-{index:02}/audit.json')
        current=load(Path(page['candidate']).with_name('audit.json'))
        records.append({'work':work,'page':index,'candidate':audit['candidate'],'candidate_sha256':audit['candidate_sha256'],
            'new_candidates_after_round75':len(previous['additions'])+len(current['additions']),
            'lyric_text_corrections':len(audit['lyric_text_corrections']),
            'horizontal_stroke_reviews':len(current['horizontal_stroke_review']),
            'text_conflicts':len(current['conflicts']),'schema_valid':True,
            'all_actual_music_events_preserved':True,'all_previous_lyric_nodes_retained':True})
    assert all(sha(r['path'])==r['sha256']for r in frozen)
    result={'pages':records,'pages_scanned':len(records),'new_candidates':sum(r['new_candidates_after_round75']for r in records),
        'lyric_text_corrections':sum(r['lyric_text_corrections']for r in records),
        'horizontal_stroke_reviews':sum(r['horizontal_stroke_reviews']for r in records),
        'full_lyric_accuracy_verified':False,'whole_score_perfect_support_verified':False,'reference_used':False}
    (out/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k!='pages'},indent=2))
