"""All28 actual source common-stem chord decision plans, before native export."""
import json
from pathlib import Path
from source_native_chord_flags import ROOT,load,sha,plan
out=ROOT/'round82/native-flags-v1';out.mkdir(exist_ok=False)
files=list((ROOT/'round82').glob('*.py'))+[ROOT/'round81/source_faint_stem.py',ROOT/'round81/source_filled_faint_stem_cluster.py']
frozen=[{'path':str(p),'sha256':sha(p)}for p in files];(out/'frozen-inputs.json').write_text(json.dumps(frozen,indent=2));rows=[]
for page in load(ROOT/'round81/final-candidates-v2/results.json')['pages']:
    folder=f"{page['work']}/page-{page['page']:02}";p=plan(ROOT/'round73/copisteria-first-v1'/folder);dest=out/folder;dest.mkdir(parents=True);file=dest/'plan.json';file.write_text(json.dumps(p,indent=2))
    rows.append({'work':page['work'],'page':page['page'],'plan':str(file),'plan_sha256':sha(file),'source_chord_groups':len(p['proposals']),'native_decision_changes':sum(len(r['changes'])for r in p['proposals'])})
    print(page['work'],page['page'],[(r['source_staff'],r['bar'],r['changes'])for r in p['proposals']],flush=True)
assert all(sha(p['path'])==p['sha256']for p in frozen)
(out/'results.json').write_text(json.dumps({'pages':rows,'source_chord_groups':sum(r['source_chord_groups']for r in rows),'native_decision_changes':sum(r['native_decision_changes']for r in rows),'reference_used':False,'whole_score_perfect_support_verified':False},indent=2))
