"""Resume terminal failed export from completed model cases, without reruns."""
import hashlib,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];run=ROOT/'round11/op53-full-entrypoint';out=ROOT/'round11/op53-resume'
out.mkdir(exist_ok=True);rows=[]
for page in range(1,7):
    file=run/f'page-{page:02}'/'source.candidate.musicxml'
    rows.append({'page':page,'candidate':str(file),'source_stage':'first actual PDF entrypoint; byte-regressed under final exporter separately'})
(ROOT/'round11/op53-resumed-pages.json').write_text(json.dumps(rows,indent=2))
for page in range(7,15):
    case=run/'baseline'/f'page-{page:02}';folder=out/f'case-{page:02}';mask=run/f'page-{page:02}'/'masks'
    command=[sys.executable,str(ROOT/'run_free_cadenza.py'),'--case',str(case),'--glyph-model',str(ROOT/'accidental-cnn/experiment3/model.pt'),'--measured-tuplets','--source-accidentals','--out',str(folder)]
    if(mask/'mapping.json').exists():command+=['--masks',str(mask)]
    with (out/f'page-{page:02}.log').open('w',encoding='utf-8')as log:subprocess.run(command,check=True,stdout=log,stderr=subprocess.STDOUT)
    manifest=json.loads((folder/'manifest.json').read_text());candidate=Path(manifest['pages'][0]['candidate'])
    rows.append({'page':page,'candidate':str(candidate),'source_stage':'actual cached-case entrypoint after zero-backup exporter fix','model_inference_repeated':False})
    (ROOT/'round11/op53-resumed-pages.json').write_text(json.dumps(rows,indent=2));print(json.dumps(rows[-1]),flush=True)
