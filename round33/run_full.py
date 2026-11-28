import hashlib,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round33';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
paths=sorted((ROOT/'scripts').glob('*.py'))+sorted((ROOT/'rhythm').glob('*.py'))+[ROOT/'run_free_cadenza.py',ROOT/'accidental-cnn/glyph_reader.py',ROOT/'accidental-cnn/experiment3/model.pt']
assert len(paths)==80;frozen=[{'path':str(p),'sha256':sha(p)}for p in paths];assert not (OUT/'production-frozen.json').exists();(OUT/'production-frozen.json').write_text(json.dumps(frozen,indent=2))
command=json.loads((ROOT/'round32/unseen-different-engraving/inference-command.json').read_text());command[-1]=str(OUT/'entrypoint-joplin');command.insert(-2,'--xml-boundaries');(OUT/'full-command.json').write_text(json.dumps(command,indent=2));subprocess.run(command,check=True)
assert all(sha(Path(r['path']))==r['sha256']for r in frozen);print('Completed four-page PDF entrypoint with80 frozen production files.')
