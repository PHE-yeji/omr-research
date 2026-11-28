"""All 28 source-bound alternate-reader lyric candidates; failures retained."""
import hashlib
import json
import time
import traceback
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'round73'))
from copisteria_lyrics import export

ROOT=Path(__file__).resolve().parents[1]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
OUT=ROOT/'round74/lyric-candidates-v1';OUT.mkdir(exist_ok=False)
files=[Path(__file__).resolve(),ROOT/'round73/copisteria_lyrics.py']
frozen=load(ROOT/'round74/source-pitch-candidates-v1/frozen-inputs.json')
frozen +=[{'path':str(p),'sha256':sha(p)}for p in files]
(OUT/'frozen-inputs.json').write_text(json.dumps(frozen,indent=2))
rows=[]
for page in load(ROOT/'round74/source-pitch-candidates-v1/results.json')['pages']:
    work,number=page['work'],page['page'];out=OUT/work/f'page-{number:02}'
    start=time.perf_counter();r={'work':work,'page':number,'completed':False,
        'whole_score_perfect_support_verified':False}
    try:
        a=export(ROOT/f'round73/copisteria-first-v1/{work}/page-{number:02}',Path(page['candidate']),
            ROOT/f'round72/lyric-rows-v4/{work}/page-{number:02}/rows.json',out)
        r.update(completed=True,candidate=a['candidate'],candidate_sha256=a['candidate_sha256'],
                 schema_valid=a['schema_valid'],all_music_events_preserved=a['all_music_events_preserved'],
                 proposed_syllables=len(a['plan']['proposals']),review_items=len(a['plan']['review']))
    except Exception:
        out.mkdir(parents=True,exist_ok=True);r['failure']=traceback.format_exc()
        (out/'failure.txt').write_text(r['failure'],encoding='utf-8')
    r['seconds']=round(time.perf_counter()-start,2);rows.append(r)
    (OUT/'progress.json').write_text(json.dumps(rows,indent=2))
    print(json.dumps({k:v for k,v in r.items()if k not in ['candidate','candidate_sha256','failure']}),flush=True)
assert all(sha(p['path'])==p['sha256']for p in frozen)
(OUT/'results.json').write_text(json.dumps({'pages':rows,'expected':28,
    'all_frozen_inputs_unchanged':True,'general_goal_complete':False},indent=2))
