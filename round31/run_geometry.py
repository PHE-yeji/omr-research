import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round31'))
from source_role_geometry import geometry
RUN=ROOT/'round29/unseen-op55no2/first-inference';load=lambda p:json.loads(p.read_text());data=geometry(RUN/'baseline/page-05/source.png',load(RUN/'page-05/augmented-segmentation.json'),load(RUN/'page-05/beam-graph.json')['unit']);OUT=ROOT/'round31/geometry';OUT.mkdir(exist_ok=True)
for key in ['segmentation','beams']:(OUT/(key+'.json')).write_text(json.dumps(data[key],indent=2))
print(json.dumps({'opposite_lobe_evidence':data['segmentation']['opposite_lobe_evidence'],'fallback_beams':[{'id':b['id'],'heads':[a['head_ids']for a in b['attacks']]}for b in data['fallback_beams']],'heads':len(data['segmentation']['heads'])},indent=2))
