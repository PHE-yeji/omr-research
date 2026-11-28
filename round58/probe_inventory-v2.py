import json,sys,time,xml.etree.ElementTree as ET
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round58'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_role_inventory import read as inventory
from source_staff_grid_prefix import extend
from source_grace_chord_clock import complete_lengths
from score_mapping import align
m=json.loads((ROOT/'round57/actual-complete-schumann/manifest.json').read_text());summary=[]
for page in m['pages']:
    case=Path(page['case']);stage=Path(page['candidate_before_complete_lane']).parent;g=cv2.imread(str(case/'source.png'),0);seg,_=extend(g,json.loads((stage/'augmented-segmentation.json').read_text()));u=json.loads((stage/'beam-graph.json').read_text())['unit'];tokens=json.loads((case/'tokens.json').read_text());base,_=align(ET.parse(case/'source.musicxml').getroot(),tokens);t=time.time();p=inventory(g,seg,tokens,u);ss=[]
    for c in p['candidates']:
        lb,rb=c['barlines'];sis=c['staff_indices'];models=[]
        for i,n in enumerate(base):
            point=n['token'].get('image_coordinates')
            if point is None or not lb['x']<point[0]<rb['x']:continue
            opts=[si for si in range(len(seg['staffs']))if si%2==int(n['staff'])-1];near=min(opts,key=lambda si:abs(np.mean([p[1]for p in seg['staffs'][si]['points'][0]['source_lines']])-point[1]))
            if near in sis:models.append(n)
        lengths,proof=complete_lengths(c['attacks'],u)if not c['issues']else([],None);c['diagnostic_lengths']=[str(l)for l,q in lengths];c['diagnostic_model_measures']=sorted({n['measure']for n in models})
        q={'measures':c['diagnostic_model_measures'],'rows':len(c['rows']),'models':len(models),'graces':sum(n['grace']for n in models),'issues':c['issues'],'lengths':c['diagnostic_lengths'],'mixed_pairs':[(q['original_head_id'],q['proof']['kind'])for q in c.get('mixed_body_proofs',[])]};ss.append(q)
    (ROOT/f'round58/page{page["page"]}-inventory-v2.json').write_text(json.dumps(p,indent=2));summary.append({'page':page['page'],'seconds':time.time()-t,'bars':ss});print(json.dumps(summary[-1],indent=2),flush=True)
(ROOT/'round58/inventory-summary-v2.json').write_text(json.dumps(summary,indent=2))
