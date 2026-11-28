"""Full 28-page source-clock sweep; all failed/withheld cases retained."""
import hashlib
import json
import time
import traceback
from pathlib import Path
from source_crossstaff_clock_v2 import plan
from crossstaff_clock_export_v2 import apply

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'round74/combined-candidates-v2';OUT.mkdir(exist_ok=False)
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
frozen=load(ROOT/'round74/lyric-candidates-v1/frozen-inputs.json')
files=[ROOT/'round74/source_crossstaff_clock_v2.py',ROOT/'round74/crossstaff_clock_export_v2.py',ROOT/'rhythm/tuplet_digits.py',Path('C:/Windows/Fonts/timesi.ttf'),Path('C:/Windows/Fonts/timesbi.ttf'),Path(__file__).resolve(),ROOT/'round74/source_crossstaff_clock.py',
       ROOT/'round74/crossstaff_clock_export.py',ROOT/'round74/source_stem_contacts.py']
frozen +=[{'path':str(p),'sha256':sha(p)}for p in files]
(OUT/'frozen-inputs.json').write_text(json.dumps(frozen,indent=2))
rows=[]
for source in load(ROOT/'round74/lyric-candidates-v1/results.json')['pages']:
    work,page=source['work'],source['page'];out=OUT/work/f'page-{page:02}'
    out.mkdir(parents=True);start=time.perf_counter()
    record={'work':work,'page':page,'completed':False,'whole_score_perfect_support_verified':False}
    try:
        p=plan(ROOT/f'round73/copisteria-first-v1/{work}/page-{page:02}',Path(source['candidate']),
               ROOT/f'round72/homr-first-v1/{work}/page-{page:02}/segmentation.json')
        (out/'plan.json').write_text(json.dumps(p,indent=2))
        audit=apply(p,Path(source['candidate']),out/'candidate.musicxml')
        (out/'audit.json').write_text(json.dumps(audit,indent=2))
        record.update(completed=True,candidate=audit['candidate'],candidate_sha256=audit['candidate_sha256'],
            source_proposals=len(p['proposals']),source_reviews=len(p['review']),
            accepted_bars=len(audit['accepted_bars']),changed_note_onsets=len(audit['changed_source_onsets']),
            synthetic_tail_changes=len(audit['synthetic_tail_changes']),schema_valid=audit['schema_valid'],
            all_source_note_content_preserved=audit['all_source_note_content_preserved'])
    except Exception:
        record['failure']=traceback.format_exc();(out/'failure.txt').write_text(record['failure'],encoding='utf-8')
    record['seconds']=round(time.perf_counter()-start,2);rows.append(record)
    (OUT/'progress.json').write_text(json.dumps(rows,indent=2))
    print(json.dumps({k:v for k,v in record.items()if k not in ['candidate','candidate_sha256','failure']}),flush=True)
assert all(sha(r['path'])==r['sha256']for r in frozen)
(OUT/'results.json').write_text(json.dumps({'pages':rows,'expected':28,'attempted':len(rows),
    'all_frozen_inputs_unchanged':True,'general_goal_complete':False},indent=2))
