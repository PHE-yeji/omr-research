"""Retain exact source-symbol identities for all outputs, including failures."""
import hashlib
import json
import time
import traceback
from pathlib import Path
from copisteria_replay import replay

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'round73/source-provenance-v1'
OUT.mkdir(exist_ok=False)
results=[]
for page in json.loads((ROOT/'round73/copisteria-first-v1/results.json').read_text())['pages']:
    case=Path(page['candidate']).parent
    target=OUT/page['work']/f'page-{page["page"]:02}'
    target.mkdir(parents=True)
    start=time.perf_counter()
    record={'work':page['work'],'page':page['page'],'completed':False}
    try:
        proof=replay(case)
        (target/'provenance.json').write_text(json.dumps(proof,indent=2))
        record.update(completed=True,emitted_notes_with_rests=len(proof['notes']),
                      exact_original_tree_replay=True,all_emitted_pitches_source_owned=True)
    except Exception:
        record['failure']=traceback.format_exc()
        (target/'failure.txt').write_text(record['failure'],encoding='utf-8')
    record['seconds']=round(time.perf_counter()-start,2)
    results.append(record)
    (OUT/'progress.json').write_text(json.dumps(results,indent=2))
    print(json.dumps({k:v for k,v in record.items()if k!='failure'}),flush=True)
(OUT/'results.json').write_text(json.dumps({'pages':results,'expected':28,
    'source_accuracy_verified':False,'general_goal_complete':False},indent=2))
