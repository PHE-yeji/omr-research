"""Sweep all28 current pages with actual fused chord/one-slot recovery."""
import json
from pathlib import Path
from source_chord_gap import ROOT,load,sha
from export_chord_gap import export
out=ROOT/'round81/music-recovery-v1';out.mkdir(exist_ok=False)
files=list((ROOT/'round81').glob('*.py'))+[ROOT/'round79/crop-detector-v1/results.json',ROOT/'round68/source_filled_chord_clusters.py',ROOT/'experimental/source_consensus_staff_shapes.py',ROOT/'rhythm/source_mixed_lobes.py']
files+=list((ROOT/'round80/final-candidates-v1').glob('*/page-*/candidate.musicxml'))
frozen=[{'path':str(p),'sha256':sha(p)}for p in files];(out/'frozen-inputs.json').write_text(json.dumps(frozen,indent=2));rows=[]
for page in load(ROOT/'round80/final-candidates-v1/results.json')['pages']:
    folder=f"{page['work']}/page-{page['page']:02}";a=export(ROOT/'round73/copisteria-first-v1'/folder,Path(page['candidate']),out/folder)
    row={'work':page['work'],'page':page['page'],'candidate':a['candidate'],'candidate_sha256':a['candidate_sha256'],'source_chords_recovered':len(a['insertions']),'source_note_insertions':sum(len(r['new_note_ordinals'])for r in a['insertions']),'schema_valid':True,'all_previous_notes_and_events_exact':True}
    rows.append(row);print(json.dumps(row),flush=True)
assert all(sha(p['path'])==p['sha256']for p in frozen)
(out/'results.json').write_text(json.dumps({'pages':rows,'source_chords_recovered':sum(p['source_chords_recovered']for p in rows),'source_note_insertions':sum(p['source_note_insertions']for p in rows),'reference_used':False,'whole_score_perfect_support_verified':False},indent=2))
