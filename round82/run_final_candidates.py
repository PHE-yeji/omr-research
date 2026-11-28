"""All28 refined candidates with new source-verified lyric ownership."""
import json
from pathlib import Path
from export_current_lyrics import ROOT,load,sha,export
out=ROOT/'round82/final-candidates-v1';out.mkdir(exist_ok=False)
files=[Path(__file__).resolve(),ROOT/'round82/export_current_lyrics.py',ROOT/'round82/copisteria_current_lyrics.py',ROOT/'round82/current_source_ownership.py']
frozen=[{'path':str(p),'sha256':sha(p)}for p in files];(out/'frozen-inputs.json').write_text(json.dumps(frozen,indent=2));rows=[]
for p in load(ROOT/'round82/music-candidates-v1/results.json')['pages']:
    folder=f"{p['work']}/page-{p['page']:02}";a=export(p['work'],p['page'],out/folder)
    r={**p,'candidate':a['candidate'],'candidate_sha256':a['candidate_sha256'],'new_source_lyrics':len(a['additions'])};rows.append(r);print(p['work'],p['page'],[r['text']for r in a['additions']],flush=True)
assert all(sha(p['path'])==p['sha256']for p in frozen)
(out/'results.json').write_text(json.dumps({'pages':rows,'new_source_lyrics':sum(r['new_source_lyrics']for r in rows),'reference_used':False,'whole_score_perfect_support_verified':False},indent=2))
