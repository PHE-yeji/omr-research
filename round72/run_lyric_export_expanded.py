"""Run provisional lyric association on all 28 pages, retaining every failure."""
import hashlib
import json
import sys
import time
import traceback
from pathlib import Path

from source_lyric_export import plan,apply

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'round72/lyric-candidates-expanded-v1'
OUT.mkdir(exist_ok=False)
sha = lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
load = lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
frozen = load(ROOT/'round71/stack-final-frozen-v1.json')
frozen += [{'path':str(p),'sha256':sha(p)}for p in [Path(__file__).resolve(),ROOT/'round72/source_lyric_export.py']]
(OUT/'frozen-inputs.json').write_text(json.dumps(frozen,indent=2))
rows=[]
for page in load(ROOT/'round72/normalized-first-v1/results.json'):
    work,number=page['work'],page['page']
    out=OUT/work/f'page-{number:02}'
    out.mkdir(parents=True)
    case=ROOT/f'round72/homr-first-v1/{work}/page-{number:02}'
    source_rows=ROOT/f'round72/lyric-rows-v4/{work}/page-{number:02}/rows.json'
    started=time.perf_counter()
    row={'work':work,'page':number,'completed':False,'source_lyric_text_accuracy_verified':False,
         'whole_score_perfect_support_verified':False,'melisma_completeness_verified':False}
    try:
        p=plan(case,Path(page['candidate']),source_rows)
        (out/'plan.json').write_text(json.dumps(p,ensure_ascii=False,indent=2),encoding='utf-8')
        target=out/'candidate.musicxml'
        audit=apply(p,Path(page['candidate']),target)
        (out/'audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf-8')
        row.update(completed=True,proposed_syllables=len(p['proposals']),review_items=len(p['review']),
                   schema_valid=audit['schema_valid'],all_music_events_preserved=audit['all_existing_events_unchanged'],
                   candidate=str(target),candidate_sha256=sha(target))
    except Exception:
        row['failure']=traceback.format_exc()
        (out/'failure.txt').write_text(row['failure'],encoding='utf-8')
    row['seconds']=round(time.perf_counter()-started,2)
    rows.append(row)
    (OUT/'progress.json').write_text(json.dumps({'pages':rows,'attempted':len(rows),'expected':28},indent=2))
    print(json.dumps({k:v for k,v in row.items()if k not in ['candidate','candidate_sha256','failure']}),flush=True)
assert all(sha(r['path'])==r['sha256']for r in frozen)
(OUT/'results.json').write_text(json.dumps({'pages':rows,'attempted':len(rows),'expected':28,
                                          'all_frozen_inputs_unchanged':True,'general_goal_complete':False},indent=2))
