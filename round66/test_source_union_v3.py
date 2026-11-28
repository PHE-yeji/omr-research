import copy
import json
import sys
from pathlib import Path

import cv2

R=Path(__file__).resolve().parents[1];O=R/'round66/source-union-controls-v3';O.mkdir(exist_ok=False)
sys.path[:0]=[str(R/'round66'),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_retained_hollow_clusters import augment,groups
from source_complete_hollow_reader import read
from source_staff_grid_prefix import extend
from source_document_ties import sha

load=lambda p:json.loads(Path(p).read_text());row=load(R/'round65/actual-complete-satie/manifest.json')['pages'][1];case=Path(row['case']);stage=Path(row['candidate_before_complete_lane']).parent;g=cv2.imread(str(case/'source.png'),0);seg,_=extend(g,load(stage/'augmented-segmentation.json'));u=load(stage/'beam-graph.json')['unit'];before=json.dumps(seg,sort_keys=True);proof=augment(g,seg,u);accepted=proof['retained_hollow_union']['accepted'];records=[]
def check(name,ok,why=None):
 records.append({'name':name,'passed':bool(ok),'reason':why});(O/'progress.json').write_text(json.dumps(records,indent=2));print(records[-1],flush=True);assert ok,name
check('one_generic_retained_union_owns_two_original_proposals',len(accepted)==1 and accepted[0]['original_ids']==[12,14])
p=accepted[0]['proof'];check('four_complete_hollow_heads_one_actual_continuous_stem',len(p['bodies'])==4 and all(b['stem']['x']==p['actual_shared_stem']['x']for b in p['bodies']))
check('each_actual_dot_owned_once',len({tuple(d)for b in p['bodies']for d in b['dots']})==4 and all(len(b['dots'])==1 for b in p['bodies']))
check('complete_original_proposal_partition',accepted[0]['body_proposal_assignments']==[[14],[14],[12],[12]])
check('source_segmentation_never_mutated',json.dumps(seg,sort_keys=True)==before)
check('recovered_bodies_replace_consumed_proposals_once',len([h for h in proof['heads']if h.get('source')=='complete_retained_hollow_union'])==4 and len(proof['heads'])==len(seg['heads'])+3+2)
check('proof_survives_json_exact',json.loads(json.dumps(p))==p)
group=accepted[0];blob=group['union_blob'];staff=seg['staffs'][group['staff_index']]
def negative(name,im):
 cv2.imwrite(str(O/(name+'.png')),im);q=read(im,blob,staff,u);(O/(name+'.json')).write_text(json.dumps(q,indent=2));check(name,not q['accepted'],q.get('reason'))
for i,b in enumerate(p['bodies']):
 im=g.copy();x,y=b['head']['center'];w,h=b['head']['size'];cv2.rectangle(im,(round(x-w/2-1),round(y-h/2-1)),(round(x+w/2+1),round(y+h/2+1)),255,-1);negative('erased_real_body_'+str(i),im)
 im=g.copy();x,y,w,h=b['dots'][0];im[y:y+h,x:x+w]=255;negative('erased_real_dot_'+str(i),im)
im=g.copy();cv2.circle(im,(674,520),4,0,-1);negative('added_unowned_dot',im)
im=g.copy();sx=round(p['actual_shared_stem']['x']);cv2.rectangle(im,(sx-3,437),(sx+3,447),255,-1);negative('cut_actual_shared_stem',im)
im=g.copy();cv2.rectangle(im,(626,511),(630,516),0,-1);negative('new_unowned_inside_claim_ink',im)
check('no_reference_pitch_or_expected_count_inputs',p['reference_used']is False and p['expected_pitch_or_count_used']is False)
check('current_source_bytes_preserved',sha(case/'source.png')==load(R/'round65/actual-complete-satie/manifest.json')['pages'][1]['source_sha256'])
(O/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'records':records},indent=2))

