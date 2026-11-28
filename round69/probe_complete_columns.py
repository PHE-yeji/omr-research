import json,sys
from pathlib import Path
import cv2
R=Path(__file__).resolve().parents[1];O=R/'round69';sys.path[:0]=[str(O),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_complete_ledger_columns import candidates,complete
load=lambda p:json.loads(Path(p).read_text());m=load(R/'round68/op48-recovered-complete-v1/manifest.json');row=m['pages'][0];case=Path(row['case']);stage=Path(row['candidate_before_complete_lane']).parent;seg=load(stage/'augmented-segmentation.json');u=load(stage/'beam-graph.json')['unit'];g=cv2.imread(str(case/'source.png'),0);probes=load(O/'ordinary-ledger-probe-v1.json')['rows'];out=[]
for p in probes:
 groups=candidates(g,seg,p['staff_index'],[p['attention']],u,p['clef'][0]);rr=[]
 for group in groups:rr.append({'rows':group,'proof':complete(g,group,seg['staffs'][p['staff_index']],u)})
 out.append({'ordinal':p['ordinal'],'groups':rr})
(O/'complete-column-probe-v3.json').write_text(json.dumps(out,indent=2));print(json.dumps([{'ordinal':p['ordinal'],'groups':[{'indices':[r['geometry']['index']for r in q['rows']],'accepted':q['proof']['accepted'],'reason':q['proof'].get('reason'),'unowned':q['proof'].get('unowned')}for q in p['groups']]}for p in out],indent=2))
