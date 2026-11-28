import hashlib,json
from pathlib import Path
OUT=Path(__file__).resolve().parent
names=['source_owned_dot_quarter.py','source_lane_stem_inventory.py','source_dotted_note_reflow.py','source_dotted_note_export.py']
rows=[{'path':str(OUT/n),'sha256':hashlib.sha256((OUT/n).read_bytes()).hexdigest()}for n in names]
target=OUT/'prototype-frozen-v2.json';assert not target.exists();target.write_text(json.dumps(rows,indent=2));print('frozen',len(rows))
