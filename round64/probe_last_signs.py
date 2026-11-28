import json,sys
from pathlib import Path
import cv2
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_legacy_accidental_shapes import candidates
O=R/'round64';m=json.loads((R/'round63/actual-complete-satie/manifest.json').read_text());row=m['pages'][1];case=Path(row['case']);g=cv2.imread(str(case/'source.png'),0);stage=Path(row['candidate_before_complete_lane']).parent;u=json.loads((stage/'beam-graph.json').read_text())['unit'];rows=[]
for point in [[820,497],[820,517],[819,537],[820,478],[820,459]]:
 rr=candidates(g,point,u,771);rows.append({'head_point':point,'candidates':rr})
(O/'last-sign-probe.json').write_text(json.dumps(rows,indent=2));print(json.dumps([{'head':r['head_point'],'candidates':[{'box':q['box'],'kind':q['classification']['kind'],'distance':q['classification']['distance'],'margin':q['classification']['margin'],'pitch_y':q['pitch_y']}for q in r['candidates']]}for r in rows],indent=2))
