"""Preserve all28 candidates while fixing source-proved restored-note slurs."""
import json
from pathlib import Path
from source_restored_slur import ROOT,load,sha,export
out=ROOT/'round79/final-candidates-v2';out.mkdir(exist_ok=False)
files=[Path(__file__).resolve(),ROOT/'round79/source_restored_slur.py',ROOT/'round79/test_restored_slur.py']
frozen=[{'path':str(p),'sha256':sha(p)}for p in files];(out/'frozen-inputs.json').write_text(json.dumps(frozen,indent=2));rows=[]
for page in load(ROOT/'round79/final-candidates-v1/results.json')['pages']:
    a=export(page['work'],page['page'],out/f"{page['work']}/page-{page['page']:02}")
    rows.append({**page,'candidate':a['candidate'],'candidate_sha256':a['candidate_sha256'],'tie_to_slur_repairs':len(a['proposals'])})
    print(page['work'],page['page'],len(a['proposals']),flush=True)
assert all(sha(r['path'])==r['sha256']for r in frozen)
(out/'results.json').write_text(json.dumps({'pages':rows,'tie_to_slur_repairs':sum(r['tie_to_slur_repairs']for r in rows),'reference_used':False,'whole_score_perfect_support_verified':False},indent=2))
