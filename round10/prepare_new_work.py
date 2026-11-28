"""Freeze inference identity before acquiring an unused work."""
import hashlib,json,sys,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
out=ROOT/'round10/new-work';out.mkdir(exist_ok=True)
paths=sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py'))
paths += [ROOT/p for p in ['run_score.py','run_free_cadenza.py','accidental-cnn/glyph_reader.py','accidental-cnn/experiment.py','accidental-cnn/experiment3/model.pt']]
paths += sorted((ROOT.parent/'homr/homr').rglob('*.py'))
paths += sorted((ROOT.parent/'homr').rglob('*.onnx'))+sorted((ROOT.parent/'homr').rglob('*.safetensors'))
frozen=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in paths]
(out/'frozen-before-new-work.json').write_text(json.dumps(frozen,indent=2))
(out/'test-plan.json').write_text(json.dumps({'work':'Schubert Impromptu D899 Op90 No2','pdf_pages':[1],'scope':'first full printed measure, both staves, all visible notes/rests and rhythm; inspect remainder for obvious failures only','inference_arguments':['--measured-tuplets'],'reference_provided_to_inference':False,'allow_tuning_before_evaluation':False},indent=2))
print('Frozen',len(frozen),'files before download',flush=True)
