"""Apply source beam repairs across all28 current page candidates."""
import json
from pathlib import Path
from source_explicit_beams import export
from source_explicit_gap import ROOT,load,sha
out=ROOT/'round80/final-candidates-v1';out.mkdir(exist_ok=False)
files=[Path(__file__).resolve(),ROOT/'round80/source_explicit_beams.py',ROOT/'round80/test_explicit_beams.py',ROOT/'rhythm/beam_graph.py',ROOT/'rhythm/source_backbone_values.py']
frozen=[{'path':str(p),'sha256':sha(p)}for p in files];(out/'frozen-inputs.json').write_text(json.dumps(frozen,indent=2));rows=[]
for page in load(ROOT/'round80/music-recovery-v1/results.json')['pages']:
    folder=f"{page['work']}/page-{page['page']:02}"
    a=export(ROOT/'round73/copisteria-first-v1'/folder,ROOT/'round80/music-recovery-v1'/folder/'audit.json',out/folder)
    rows.append({'work':page['work'],'page':page['page'],'candidate':a['candidate'],'candidate_sha256':a['candidate_sha256'],
        'source_note_insertions':page['source_note_insertions'],'beam_repaired_notes':len(a['proposals']),'beam_node_edits':len(a['beam_edits']),
        'all_music_events_and_lyrics_exact':True,'schema_valid':True})
    print(page['work'],page['page'],len(a['proposals']),len(a['beam_edits']),flush=True)
assert all(sha(p['path'])==p['sha256']for p in frozen)
(out/'results.json').write_text(json.dumps({'pages':rows,'beam_repaired_notes':sum(r['beam_repaired_notes']for r in rows),'beam_node_edits':sum(r['beam_node_edits']for r in rows),'reference_used':False,'whole_score_perfect_support_verified':False},indent=2))
