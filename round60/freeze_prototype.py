import hashlib,json
from pathlib import Path
OUT=Path(__file__).resolve().parent
names=['source_crosschecked_staff_ruler.py','source_consensus_staff_shapes.py','source_consensus_ruler_pitch.py','source_consensus_mixed_bodies.py','source_consensus_preserved_grace.py','source_component_flags.py','source_attached_rail_stacks.py','source_attached_stem_values.py','source_complete_role_inventory.py','source_barline_crossing_curves.py','source_structural_beam_numerals.py','source_consensus_sign_exclusion.py','source_ordinary_staff_clock.py','source_ordinary_staff_export.py']
target=OUT/'prototype-frozen-v2.json';assert not target.exists();target.write_text(json.dumps([{'path':str(OUT/n),'sha256':hashlib.sha256((OUT/n).read_bytes()).hexdigest()}for n in names],indent=2));print('frozen',len(names))
