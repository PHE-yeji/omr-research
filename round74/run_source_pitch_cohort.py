"""Apply the independently proved gross-position fix to all 28 frozen outputs."""
import hashlib
import json
import time
import traceback
from pathlib import Path
from source_pitch_with_actual_clef import correct

ROOT=Path(__file__).resolve().parents[1]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
OUT=ROOT/'round74/source-pitch-candidates-v1'
OUT.mkdir(exist_ok=False)
files=[ROOT/'round74/source_actual_line_clef.py',ROOT/'round74/source_pitch_with_actual_clef.py',Path(__file__).resolve(),ROOT/'round73/source_pitch_outliers.py',ROOT/'round73/source_pitch_outliers_v2.py',ROOT/'round73/test_pitch_export_preservation.py',ROOT/'round73/copisteria_replay.py']
frozen=[{'path':str(p),'sha256':sha(p)}for p in files]
frozen+=load(ROOT/'round73/copisteria-first-v1/frozen-inputs.json')
(OUT/'frozen-inputs.json').write_text(json.dumps(frozen,indent=2))
results=[]
for p in load(ROOT/'round73/copisteria-first-v1/results.json')['pages']:
    work,page=p['work'],p['page']
    output=OUT/work/f'page-{page:02}'
    start=time.perf_counter()
    row={'work':work,'page':page,'completed':False,'whole_score_perfect_support_verified':False}
    try:
        a=correct(Path(p['candidate']).parent,
            ROOT/f'round72/homr-first-v1/{work}/page-{page:02}/segmentation.json',output)
        row.update(completed=True,candidate=a['candidate'],candidate_sha256=a['candidate_sha256'],
                   source_position_overrides=a['source_position_overrides'],
                   changed_pitch_events=len(a['actual_event_changes']),schema_valid=a['schema_valid'],
                   all_clocks_roles_counts_preserved=a['all_music_events_preserved_except_source_proved_pitch_fields'])
    except Exception:
        output.mkdir(exist_ok=True,parents=True)
        row['failure']=traceback.format_exc()
        (output/'failure.txt').write_text(row['failure'],encoding='utf-8')
    row['seconds']=round(time.perf_counter()-start,2)
    results.append(row)
    (OUT/'progress.json').write_text(json.dumps(results,indent=2))
    print(json.dumps({k:v for k,v in row.items()if k not in ['candidate','candidate_sha256','failure']}),flush=True)
assert all(sha(r['path'])==r['sha256']for r in frozen)
(OUT/'results.json').write_text(json.dumps({'pages':results,'expected':28,
    'all_frozen_inputs_unchanged':True,'general_goal_complete':False},indent=2))
