import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round31';files=[OUT/name for name in ['physical_roles.py','source_role_geometry.py','export_roles.py']];frozen=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in files];(OUT/'prototype-frozen.json').write_text(json.dumps(frozen,indent=2));old=json.loads((ROOT/'round30/production-frozen.json').read_text());assert all(hashlib.sha256(Path(r['path']).read_bytes()).hexdigest()==r['sha256']for r in old);print('Prototype3 files frozen; production75 files unchanged.')
