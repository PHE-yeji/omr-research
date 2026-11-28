import copy,json,sys
from pathlib import Path
import cv2,numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'round63'),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_hollow_cluster_recovery import read,augment
from source_mixed_lobes import templates
O=R/'round63/hollow-controls-v7';O.mkdir(exist_ok=False);m=json.loads((R/'round62/actual-complete-satie/manifest.json').read_text());row=m['pages'][0];case=Path(row['case']);stage=Path(row['candidate_before_complete_lane']).parent;g=cv2.imread(str(case/'source.png'),0);seg=json.loads((stage/'augmented-segmentation.json').read_text());u=json.loads((stage/'beam-graph.json').read_text())['unit'];original=next(q for q in seg['mask_core_recovery']['removed_invalid_heads']if q['old_id']==192);blob=original['head'];staff=seg['staffs'][1];p=read(g,blob,staff,u);records=[]
def record(name,ok,proof=None):
 records.append({'name':name,'passed':bool(ok),'reason':proof.get('reason')if proof else None});(O/'progress.json').write_text(json.dumps(records,indent=2));print(records[-1],flush=True);assert ok,name
record('three_real_bodies_one_actual_shared_stem',p['accepted']and len(p['bodies'])==3 and all(q['stem']['x']==p['actual_shared_stem']['x']for q in p['bodies']))
record('source_proof_survives_json_persistence',json.loads(json.dumps(p))==p)
record('no_expected_pitch_or_count_inputs',p['expected_pitch_or_count_used']is False and p['reference_used']is False)
cases=[]
for index,body in enumerate(p['bodies']):
 im=g.copy();x,y=body['head']['center'];w,h=body['head']['size'];cv2.rectangle(im,(round(x-w/2-2),round(y-h/2-1)),(round(x+w/2+2),round(y+h/2+1)),255,-1);cases.append((f'erase_complete_body{index}',im))
 im=g.copy();cv2.ellipse(im,(x,y),(5,4),-20,0,360,0,-1);cases.append((f'fill_hollow_body{index}',im))
 im=g.copy();cv2.rectangle(im,(x-12,y-2),(x-5,y+5),255,-1);cases.append((f'break_hollow_ring{index}',im))
im=g.copy();sx=round(p['actual_shared_stem']['x']);cv2.rectangle(im,(sx-3,613),(sx+3,625),255,-1);cases.append(('cut_actual_common_stem',im))
im=g.copy();cv2.line(im,(1511-10,610),(1511-10,700),0,3);cases.append(('add_opposite_actual_stem',im))
for t in templates(round(u,1)):
 if t['kind']!='filled':continue
 im=g.copy();a=t['ink'];h,w=a.shape;cx,cy=1511,662;region=im[cy-h//2:cy-h//2+h,cx-w//2:cx-w//2+w];region[a>0]=0;cases.append(('add_actual_full_filled_body_'+t['font'],im))
im=g.copy();cv2.circle(im,(1537,652),4,0,-1);cases.append(('different_dot_value_on_one_body',im))
for name,image in cases:
 cv2.imwrite(str(O/(name+'.png')),image);q=read(image,blob,staff,u);(O/(name+'.json')).write_text(json.dumps(q,indent=2));record(name,not q['accepted'],q)
before=json.dumps(seg,sort_keys=True);out=augment(g,seg,u);record('original_segmentation_is_never_mutated',json.dumps(seg,sort_keys=True)==before);record('all_nine_positive_clusters_restored_as27_source_heads',len(out['heads'])-len(seg['heads'])==27 and len(out['hollow_cluster_recovery']['accepted'])==9);record('unresolved_regions_retained_as_coverage_vetoes',len(out['hollow_cluster_recovery']['unresolved_removed_regions'])==3)
(O/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'records':records},indent=2))





