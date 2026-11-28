import copy,json,sys
from pathlib import Path
import cv2
R=Path(__file__).resolve().parents[1];O=R/'round68/rail-controls-v1';O.mkdir(exist_ok=False);sys.path[:0]=[str(R/'round68'),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_cluster_beams import recover
load=lambda p:json.loads(Path(p).read_text());g=cv2.imread(str(R/'round67/unseen-op48no1/first-inference/baseline/page-05/source.png'),0);seg=load(R/'round68/page05-rebuild-v2/augmented-segmentation.json');u=load(R/'round68/page05-rebuild-v2/beam-graph.json')['unit'];groups=[q for q in seg['filled_chord_cluster_recovery']['accepted']if q['original_head_id']in [171,183]];seg['filled_chord_cluster_recovery']['accepted']=groups;seg['heads']=[h for h in seg['heads']if 360<h['center'][0]<485 and 2280<h['center'][1]<2510];raw={'beams':[],'unit':u};before=json.dumps(seg,sort_keys=True);rows=[]
def check(name,ok,reason=None):
 rows.append({'name':name,'passed':bool(ok),'reason':reason});print(rows[-1],flush=True);(O/'progress.json').write_text(json.dumps(rows,indent=2));assert ok,name
p=recover(g,raw,seg);(O/'positive.json').write_text(json.dumps(p,indent=2));check('actual_three_source_columns_and_eight_heads',len(p['beams'])==1 and p['beams'][0]['attack_count']==3 and p['beams'][0]['heads']==8);check('original_source_structures_unchanged',json.dumps(seg,sort_keys=True)==before and not raw['beams'])
def negative(name,im,s=seg):
 q=recover(im,raw,s);(O/(name+'.json')).write_text(json.dumps(q,indent=2));cv2.imwrite(str(O/(name+'.png')),im[2230:2505,360:490]);check(name,not q['beams'])
im=g.copy();cv2.rectangle(im,(408,2238),(459,2284),255,-1);negative('erased_actual_thick_rail',im)
im=g.copy();cv2.rectangle(im,(389,2380),(398,2393),255,-1);negative('cut_first_independent_stem',im)
im=g.copy();cv2.rectangle(im,(428,2278),(437,2290),255,-1);negative('cut_middle_cluster_stem',im)
s=copy.deepcopy(seg);s['filled_chord_cluster_recovery']['accepted'][0]['staff_index']=4;negative('clusters_on_different_staffs_rejected',g,s)
check('no_reference_input',all(not b['reference_used']for b in p['beams']))
(O/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(rows),'rows':rows},indent=2))
