"""Freeze recognition before acquiring a score or evaluation reference."""
import datetime,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round20/new-work';OUT.mkdir(parents=True,exist_ok=True)
prior=json.loads((ROOT/'round14/new-work/frozen-before-new-work.json').read_text())
files=set(Path(r['path'])for r in prior)
files.update((ROOT/'rhythm').glob('*.py'));files.update((ROOT/'scripts').glob('*.py'))
files.update([ROOT/'run_free_cadenza.py',ROOT/'run_score.py'])
files.update((ROOT.parent/'homr/homr').rglob('*.py'))
for name in ['times.ttf','timesbd.ttf','timesi.ttf','timesbi.ttf','georgiab.ttf','cambriab.ttf','palab.ttf']:
    files.add(Path(r'C:\Windows\Fonts')/name)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
manifest=[{'path':str(p),'sha256':sha(p)}for p in sorted(files)if p.is_file()]
selection={'work':'Chopin Nocturne Op15 No2','page_selection_before_acquisition':'last PDF page','reason':'Previously unused work; dense printed piano score rather than reusing Op27/Op45/Op9 developments',
 'frozen_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'model_checkpoint':'homr509','author_reference_not_acquired':True,'code_changes_after_first_inference_allowed_only_as_development':True}
assert not (OUT/'selection.json').exists(),'Preserve frozen acquisition record'
(OUT/'selection.json').write_text(json.dumps(selection,indent=2));(OUT/'frozen-before-new-work.json').write_text(json.dumps(manifest,indent=2));print(json.dumps({'frozen_files':len(manifest),**selection},indent=2))
