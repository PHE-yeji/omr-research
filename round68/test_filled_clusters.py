"""Destructive-image counterfactuals, on copies; originals stay immutable."""
import argparse,copy,json,sys
from pathlib import Path
import cv2
R=Path(__file__).resolve().parents[1];ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();O=a.out;O.mkdir(exist_ok=False);sys.path[:0]=[str(R/'round68'),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_filled_chord_clusters import read
load=lambda p:json.loads(Path(p).read_text());case=R/'round67/unseen-op48no1/first-inference/baseline/page-05';stage=R/'round67/unseen-op48no1/first-inference/page-05/page-05';g=cv2.imread(str(case/'source.png'),0);seg=load(stage/'augmented-segmentation.json');u=load(stage/'beam-graph.json')['unit'];rows=[]
def check(name,ok,reason=None):
 rows.append({'name':name,'passed':bool(ok),'reason':reason});(O/'progress.json').write_text(json.dumps(rows,indent=2));print(rows[-1],flush=True);assert ok,name
for hid in [170,183]:
 blob=seg['heads'][hid];staff=seg['staffs'][5];before=json.dumps(blob,sort_keys=True);p=read(g,blob,staff,u);check(f'actual_cluster_{hid}',p['accepted'] and len(p['bodies'])==3)
 check(f'no_input_mutation_{hid}',json.dumps(blob,sort_keys=True)==before)
 def negative(name,im):
  q=read(im,blob,staff,u);(O/(name+'.json')).write_text(json.dumps(q,indent=2));cv2.imwrite(str(O/(name+'.png')),im[2200:2430,400:550]);check(name,not q['accepted'],q.get('reason'))
 for j,b in enumerate(p['bodies']):
  im=g.copy();x,y=b['head']['center'];w,h=b['head']['size'];cv2.rectangle(im,(round(x-w/2-1),round(y-h/2-1)),(round(x+w/2+1),round(y+h/2+1)),255,-1);negative(f'{hid}_erased_body_{j}',im)
 im=g.copy();s=p['actual_common_stem'];sx=round(s['x']);yy=round((s['free_y']+min(b['head']['center'][1]for b in p['bodies']))/2);cv2.rectangle(im,(sx-4,yy-5),(sx+4,yy+5),255,-1);negative(f'{hid}_cut_common_stem',im)
 im=g.copy();x,y=p['bodies'][0]['head']['center'];cv2.rectangle(im,(x-11,y+8),(x-7,y+13),0,-1);negative(f'{hid}_unowned_actual_ink',im)
 check(f'json_roundtrip_{hid}',p==json.loads(json.dumps(p)))
check('no_reference_or_target_count_input',not p['reference_used'] and not p['expected_pitch_or_body_count_used'])
(O/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(rows),'rows':rows},indent=2))
