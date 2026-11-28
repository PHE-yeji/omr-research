"""Freeze the inference stack before identifying or fetching a new work."""
import datetime, hashlib, json, platform, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'round32/unseen-different-engraving'
OUT.mkdir(exist_ok=True)
assert not (OUT/'frozen-before-acquisition.json').exists()
old=json.loads((ROOT/'round29/unseen-op55no2/frozen-before-acquisition.json').read_text())
paths={Path(r['path']) for r in old}
paths.update(ROOT/'rhythm'/p.name for p in (ROOT/'rhythm').glob('*.py'))
paths.update((ROOT/'scripts').glob('*.py'))
paths.update((ROOT/'accidental-cnn/fonts').glob('*tf'))
paths.update([ROOT/'run_free_cadenza.py',ROOT/'run_score.py',ROOT/'round32/run_new_unseen.py'])
rows=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(paths)]
(OUT/'frozen-before-acquisition.json').write_text(json.dumps(rows,indent=2))
record={'frozen_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'files':len(rows),'python':sys.version,'platform':platform.platform(),'selection_rule':'Choose a different composer/engraving; evaluate the entire final page, fixed before PDF acquisition. Infer all pages for source context. Acquire no MusicXML reference until the candidate is sealed.','excluded_works':['all prior33 development pages','Chopin Op53/45/27/15No2/62No1/55No2','Brahms Op118No2 (indexed PDF source text exposed before this freeze)'],'new_work_not_selected_or_acquired':True,'pretraining_exposure_unknown':True,'full_success_not_assumed':True}
(OUT/'freeze-record.json').write_text(json.dumps(record,indent=2))
print(json.dumps(record,indent=2))
