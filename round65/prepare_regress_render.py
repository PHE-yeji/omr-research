from pathlib import Path

R=Path(__file__).resolve().parents[1];O=R/'round65'
s=(R/'round63/regress.py').read_text().replace("R/'round63'","R/'round65'").replace("round63/prior-regression-","round65/prior-regression-").replace('from source_recovered_chord_clock import plan','from source_symbol_owned_chord_clock_v3 import plan')
(O/'regress.py').write_text(s)
s=(R/'round64/verify_render.py').read_text().replace("O=R/'round64'","O=R/'round65'").replace('rendered-pitch-preserving','rendered-symbol-owned').replace('mi not in [5]','mi not in [47]')
(O/'verify_render.py').write_text(s)
s=(R/'round64/render_actual_measures.cjs').read_text().replace('rendered-pitch-preserving-','rendered-symbol-owned-')
(O/'render_actual_measures.cjs').write_text(s)
print('Prepared regression and actual final-bar render verification')
