import json
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];old={r['case']:r for r in json.loads((ROOT/'round18/prior-regression-final/results.json').read_text())};OUT=ROOT/'round27/arpeggio-reuse-crops';OUT.mkdir(exist_ok=True);rows=[]
for case in ['op53-page-07','op53-page-13']:
    file=ROOT/'round27/arpeggio-old-regression'/case/'plan.json';p=json.loads(file.read_text())['proposals'][0];geom=json.loads((Path(old[case]['candidate']).parent/'input-geometry.json').read_text());source=Path(geom['case'])/'source.png';g=cv2.imread(str(source),0);s=json.loads(Path(geom['segmentation']).read_text());b=json.loads(Path(geom['current_detector_beams']).read_text());u=b['unit'];hh=[s['heads'][i]for i in p['head_ids']];x1,y1,w,h=p['actual_wavy_line']['source_box'];xa=max(0,round(x1-.5*u));xb=min(g.shape[1],round(max(x['center'][0]for x in hh)+2*u));ya=max(0,round(y1-1.2*u));yb=min(g.shape[0],round(y1+h+1.8*u));target=OUT/(case+'.png');cv2.imwrite(str(target),cv2.resize(g[ya:yb,xa:xb],None,fx=3,fy=3,interpolation=cv2.INTER_NEAREST));rows.append({'case':case,'local_measure':p['measure'],'pitches':p['pitches'],'source':str(source),'crop':str(target),'proof_box':p['actual_wavy_line']['source_box']})
(OUT/'sources.json').write_text(json.dumps(rows,indent=2));print(json.dumps(rows,indent=2))
