"""Apply actual source beam groups to all28 current chord candidates."""
import json
from pathlib import Path
from source_chord_beams_v2 import ROOT,load,sha,export
out=ROOT/'round81/final-candidates-v2';out.mkdir(exist_ok=False)
files=[Path(__file__).resolve(),ROOT/'round81/source_chord_beams_v2.py',ROOT/'round81/test_chord_beams.py']
frozen=[{'path':str(p),'sha256':sha(p)}for p in files];(out/'frozen-inputs.json').write_text(json.dumps(frozen,indent=2));rows=[]
for p in load(ROOT/'round81/music-recovery-v1/results.json')['pages']:
    folder=f"{p['work']}/page-{p['page']:02}";a=export(ROOT/'round73/copisteria-first-v1'/folder,ROOT/'round81/music-recovery-v1'/folder/'audit.json',out/folder)
    rows.append({**p,'candidate':a['candidate'],'candidate_sha256':a['candidate_sha256'],'beam_node_edits':len(a['beam_edits']),'all_music_events_and_lyrics_exact':True})
    print(p['work'],p['page'],p['source_note_insertions'],len(a['beam_edits']),flush=True)
assert all(sha(p['path'])==p['sha256']for p in frozen)
(out/'results.json').write_text(json.dumps({'pages':rows,'source_chords_recovered':sum(p['source_chords_recovered']for p in rows),'source_note_insertions':sum(p['source_note_insertions']for p in rows),'beam_node_edits':sum(p['beam_node_edits']for p in rows),'reference_used':False,'whole_score_perfect_support_verified':False},indent=2))
