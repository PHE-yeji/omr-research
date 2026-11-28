import json,subprocess,hashlib
from pathlib import Path
out=Path(__file__).resolve().parent/"voice-final";f=json.loads((out/"production-frozen.json").read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();assert all(sha(r["path"])==r["sha256"]for r in f);subprocess.run(json.loads((out/"cached-entrypoint-command.json").read_text()),check=True);assert all(sha(r["path"])==r["sha256"]for r in f);print("Cached original page03 entrypoint completed under105 immutable production files.")
