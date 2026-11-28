"""Preserve source crops and all correlated OCR decisions for all28 pages."""
import json
from pathlib import Path
from source_vacant_attack_lyrics import ROOT,load,refine
import hashlib
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
out=ROOT/'round82/vacant-lyric-rows-v1';out.mkdir(exist_ok=False)
files=[Path(__file__).resolve(),ROOT/'round82/source_vacant_attack_lyrics.py',ROOT/'round82/copisteria_current_lyrics.py',ROOT/'round82/current_source_ownership.py']
frozen=[{'path':str(p),'sha256':sha(p)}for p in files];(out/'frozen-inputs.json').write_text(json.dumps(frozen,indent=2));pages=[]
for p in load(ROOT/'round82/music-candidates-v1/results.json')['pages']:
    folder=f"{p['work']}/page-{p['page']:02}";r=refine(p['work'],p['page'],out/folder);file=out/folder/'rows.json';pages.append({'work':p['work'],'page':p['page'],'rows':str(file),'rows_sha256':sha(file),'reread_glyphs':len(r['source_isolated_rereads']),'supported_glyphs':len(r['source_isolated_supports'])})
    print(p['work'],p['page'],[(s['text'],s['glyph']['x'])for s in r['source_isolated_supports']],flush=True)
assert all(sha(p['path'])==p['sha256']for p in frozen)
(out/'results.json').write_text(json.dumps({'pages':pages,'reread_glyphs':sum(p['reread_glyphs']for p in pages),'supported_glyphs':sum(p['supported_glyphs']for p in pages),'reference_used':False,'full_lyric_accuracy_verified':False},indent=2))
