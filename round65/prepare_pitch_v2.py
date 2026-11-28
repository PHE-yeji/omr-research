from pathlib import Path

R=Path(__file__).resolve().parents[1];O=R/'round65'
s=(O/'source_symbol_owned_chord_clock.py').read_text()
anchor="   key=keys[int(r['staff'])-1];sign=explicit.get(j)\n"
replacement=anchor+"   if 'source_note'in r and (r['step'],r['octave'])==(r['source_note']['step'],r['source_note']['octave'])and (sign is None or sign['alter']==r['source_note']['alter']):continue\n"
assert s.count(anchor)==1;s=s.replace(anchor,replacement)
(O/'source_symbol_owned_chord_clock_v2.py').write_text(s)
s=(O/'source_symbol_owned_chord_export.py').read_text().replace('from source_symbol_owned_chord_clock import plan as replan','from source_symbol_owned_chord_clock_v2 import plan as replan')
(O/'source_symbol_owned_chord_export_v2.py').write_text(s)
s=(O/'development_v2.py').read_text().replace('from source_symbol_owned_chord_clock import plan','from source_symbol_owned_chord_clock_v2 import plan').replace('from source_symbol_owned_chord_export import apply','from source_symbol_owned_chord_export_v2 import apply')
(O/'development_v2.py').write_text(s)
s=(R/'round64/evaluate_development.py').read_text().replace("O=R/'round64'","O=R/'round65'").replace("R/'round63/actual-complete-satie/manifest.json'","R/'round64/actual-complete-satie/manifest.json'").replace("R/'round63/actual-complete-satie/candidate.musicxml'","R/'round64/actual-complete-satie/candidate.musicxml'")
(O/'evaluate_development.py').write_text(s)
print('Prepared v2: independent proof required for changed or added pitch; unrelated existing pitches remain exact')
