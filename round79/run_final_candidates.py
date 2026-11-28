"""All28 source-recovered candidates with conservative source lyric ownership."""
import json
from pathlib import Path
from export_recovered_lyrics import export,ROOT,load,sha
out=ROOT/'round79/final-candidates-v1';out.mkdir(exist_ok=False)
files=[Path(__file__).resolve(),ROOT/'round79/export_recovered_lyrics.py']+list((ROOT/'round79/beam-candidates-v1').glob('*/page-*/candidate.musicxml'))
frozen=[{'path':str(p),'sha256':sha(p)}for p in files];(out/'frozen-inputs.json').write_text(json.dumps(frozen,indent=2));rows=[]
for page in load(ROOT/'round79/beam-candidates-v1/results.json')['pages']:
    folder=f"{page['work']}/page-{page['page']:02}";a=export(page['work'],page['page'],out/folder)
    r={'work':page['work'],'page':page['page'],'candidate':a['candidate'],'candidate_sha256':a['candidate_sha256'],
        'source_note_insertions':page['source_note_insertions'],'beam_node_edits':page['beam_node_edits'],'new_lyrics':len(a['additions']),
        'schema_valid':True,'all_previous_notes_beams_and_lyrics_exact':True};rows.append(r);print(page['work'],page['page'],r['new_lyrics'],flush=True)
assert all(sha(r['path'])==r['sha256']for r in frozen)
(out/'results.json').write_text(json.dumps({'pages':rows,'new_lyrics':sum(r['new_lyrics']for r in rows),'reference_used':False,'whole_score_perfect_support_verified':False},indent=2))
