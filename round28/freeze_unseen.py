"""Freeze before acquiring a different printed composition or its reference."""
import datetime,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round28/unseen-op62';OUT.mkdir(exist_ok=True)
assert not (OUT/'selection.json').exists(),'Never overwrite a frozen unseen selection'
paths={Path(r['path'])for r in json.loads((ROOT/'round20/new-work/frozen-before-new-work.json').read_text())};paths.update((ROOT/'rhythm').glob('*.py'));paths.update((ROOT/'scripts').glob('*.py'));paths.update([ROOT/'run_free_cadenza.py',ROOT/'run_score.py']);paths.update((ROOT.parent/'homr/homr').rglob('*.py'));rows=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in sorted(paths)if p.is_file()]
selection={'work':'Chopin Nocturne Op62 No1','pdf_page_selection_before_acquisition':'last PDF page','rationale':'New composition absent from current local score filenames; keep entire page rather than choosing successful excerpts','frozen_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'reference_not_acquired':True,'no_training_or_tuning_on_this_work_in_current_experiment':True,'all_current_experimental_source_flags_enabled':True,'whole_page_success_not_assumed':True}
(OUT/'selection.json').write_text(json.dumps(selection,indent=2));(OUT/'frozen-before-acquisition.json').write_text(json.dumps(rows,indent=2));print(json.dumps({'files':len(rows),**selection},indent=2))
