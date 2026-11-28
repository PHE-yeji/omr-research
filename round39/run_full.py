import hashlib,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round39';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
paths=sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py'))+[ROOT/'run_free_cadenza.py',ROOT/'accidental-cnn/glyph_reader.py',ROOT/'accidental-cnn/experiment3/model.pt'];assert len(paths)==92
frozen=[{'path':str(p),'sha256':sha(p)}for p in paths];assert not(OUT/'production-frozen.json').exists();(OUT/'production-frozen.json').write_text(json.dumps(frozen,indent=2))
cmd=json.loads((ROOT/'round38/full-command.json').read_text());cmd[-1]=str(OUT/'entrypoint-final');cmd[-2:-2]=['--source-contested-role'];(OUT/'full-command.json').write_text(json.dumps(cmd,indent=2));subprocess.run(cmd,check=True);assert all(sha(r['path'])==r['sha256']for r in frozen);print('Completed full original4pagePDF with92unchangedproductionfiles.')
