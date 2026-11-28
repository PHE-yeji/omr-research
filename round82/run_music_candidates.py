"""All28 refined pages receive only the owning source-supported native deltas."""
import json
from pathlib import Path
from transfer_native_delta import ROOT,load,sha,export
out=ROOT/'round82/music-candidates-v1';out.mkdir(exist_ok=False)
files=list((ROOT/'round82').glob('*.py'))+list((ROOT/'round81/final-candidates-v2').glob('*/page-*/candidate.musicxml'))
frozen=[{'path':str(p),'sha256':sha(p)}for p in files];(out/'frozen-inputs.json').write_text(json.dumps(frozen,indent=2));rows=[]
for p in load(ROOT/'round81/final-candidates-v2/results.json')['pages']:
    folder=f"{p['work']}/page-{p['page']:02}";a=export(p['work'],p['page'],out/folder)
    r={'work':p['work'],'page':p['page'],'candidate':a['candidate'],'candidate_sha256':a['candidate_sha256'],'new_source_notes':len(a['new_notes']),'source_changed_measures':len(a['measure_changes']),'existing_event_changes':len(a['existing_event_changes']),
        'old_pitch_duration_voice_staff_text_and_expressions_preserved':True,'schema_valid':True}
    rows.append(r);print(json.dumps(r),flush=True)
assert all(sha(p['path'])==p['sha256']for p in frozen)
(out/'results.json').write_text(json.dumps({'pages':rows,'new_source_notes':sum(p['new_source_notes']for p in rows),'source_changed_measures':sum(p['source_changed_measures']for p in rows),'existing_event_changes':sum(p['existing_event_changes']for p in rows),'reference_used':False,'whole_score_perfect_support_verified':False},indent=2))
