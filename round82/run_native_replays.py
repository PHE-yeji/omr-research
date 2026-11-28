"""Replay only pages with source-proved native chord changes; retain both trees."""
import json
from pathlib import Path
from native_source_replay import ROOT,load,sha,export
out=ROOT/'round82/native-replays-v1';out.mkdir(exist_ok=False)
files=[Path(__file__).resolve(),ROOT/'round82/native_source_replay.py',ROOT/'round82/source_native_chord_flags.py']
frozen=[{'path':str(p),'sha256':sha(p)}for p in files];(out/'frozen-inputs.json').write_text(json.dumps(frozen,indent=2));rows=[]
for p in load(ROOT/'round82/native-flags-v1/results.json')['pages']:
    if not p['native_decision_changes']:continue
    assert sha(p['plan'])==p['plan_sha256'];plan=load(p['plan']);folder=f"{p['work']}/page-{p['page']:02}"
    a=export(ROOT/'round73/copisteria-first-v1'/folder,plan,out/folder)
    row={'work':p['work'],'page':p['page'],'audit':str(out/folder/'audit.json'),'audit_sha256':sha(out/folder/'audit.json'),'changed_measures':a['changed_measures'],'new_source_events':len(a['new_native_source_events']),'existing_event_changes':len(a['event_changes'])};rows.append(row)
    print(json.dumps(row),flush=True)
assert all(sha(p['path'])==p['sha256']for p in frozen)
(out/'results.json').write_text(json.dumps({'pages':rows,'new_source_events':sum(p['new_source_events']for p in rows),'reference_used':False,'whole_score_perfect_support_verified':False},indent=2))
