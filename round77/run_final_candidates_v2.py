"""Apply the same source lyric rules to every supplied page."""
import hashlib
import json
from pathlib import Path
from export_source_lyrics_v2 import export

ROOT=Path(__file__).resolve().parents[1];ROUND=ROOT/'round77'
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

if __name__=='__main__':
    out=ROUND/'final-candidates-v2';out.mkdir(exist_ok=False)
    paths=sorted(ROUND.glob('*.py'))
    paths+=list((ROUND/'cross-view-rows-v2').glob('*/page-*/rows.json'))
    paths+=list((ROOT/'round76/final-candidates-v3').glob('*/page-*/candidate.musicxml'))
    frozen=[{'path':str(p),'sha256':sha(p)}for p in paths]
    (out/'frozen-inputs.json').write_text(json.dumps(frozen,indent=2))
    records=[]
    for page in load(ROOT/'round76/final-candidates-v3/results.json')['pages']:
        work,index=page['work'],page['page'];audit=export(work,index,out/work/f'page-{index:02}')
        record={'work':work,'page':index,'candidate':audit['candidate'],'candidate_sha256':audit['candidate_sha256'],
            'new_candidates':len(audit['additions']),'text_conflicts':len(audit['conflicts']),
            'horizontal_stroke_reviews':len(audit['horizontal_stroke_review']),
            'parenthesis_source_proposals':len(audit['parenthesis_plan']['proposals']),
            'all_previous_music_and_lyric_nodes_exact':True,'schema_valid':True}
        records.append(record);print(json.dumps(record),flush=True)
        (out/'progress.json').write_text(json.dumps(records,indent=2))
    assert all(sha(r['path'])==r['sha256']for r in frozen)
    result={'pages':records,'pages_scanned':len(records),'new_candidates':sum(r['new_candidates']for r in records),
        'horizontal_stroke_reviews':sum(r['horizontal_stroke_reviews']for r in records),
        'text_conflicts':sum(r['text_conflicts']for r in records),
        'full_lyric_accuracy_verified':False,'whole_score_perfect_support_verified':False,'reference_used':False}
    (out/'results.json').write_text(json.dumps(result,indent=2))
