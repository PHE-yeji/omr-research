import json,sys,copy
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round60'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_component_flags import read as flag
from source_attached_rail_stacks import read as rail
OUT=ROOT/'round60/attached-reader-controls-v2';OUT.mkdir(exist_ok=False);records=[]
m=json.loads((ROOT/'round59/actual-complete-schumann-v2/manifest.json').read_text());r=m['pages'][0];stage=Path(r['candidate_before_complete_lane']).parent;case=Path(r['case']);seg=json.loads((stage/'augmented-segmentation.json').read_text());u=json.loads((stage/'beam-graph.json').read_text())['unit'];g=cv2.imread(str(case/'source.png'),0)
def record(name,passed,image=None,proof=None):
 row={'name':name,'passed':bool(passed)};records.append(row)
 if image is not None:cv2.imwrite(str(OUT/(name+'.png')),image)
 (OUT/(name+'.json')).write_text(json.dumps(proof,indent=2));(OUT/'progress.json').write_text(json.dumps(records,indent=2));print(json.dumps(row),flush=True);assert passed,name
for hid,si in[(182,3),(191,2)]:
 h=seg['heads'][hid];staff=seg['staffs'][si];p=flag(g,h,staff,u,True);record(f'actual_h{hid}_eighth_flag',p is not None and p['accepted']and p['level']==1,proof=p)
 im=g.copy();x=p['source_stem']['x'];fy=p['source_stem']['free_y'];cv2.rectangle(im,(round(x+4),round(fy-3)),(round(x+2*u),round(fy+2.5*u)),255,-1);q=flag(im,h,staff,u,True);record(f'h{hid}_remove_actual_flag',q is None or not q['accepted'],im,q)
 im=g.copy();cv2.rectangle(im,(round(x-3),round(fy+10)),(round(x+3),round(fy+16)),255,-1);q=flag(im,h,staff,u,True);record(f'h{hid}_cut_stem',q is None or not q['accepted'],im,q)
for up in [0,1]:
 from source_adjacent_whole import read as adjacent
 staff={'points':[{'source_lines':[[x,y]for y in[270,290,310,330,350]]}for x in[100,550]]};seed=cv2.imread(str(ROOT/f'round56/flag-exclusion-{up}/Bravura.otf_0.75_level1.png'),0);pair=adjacent(seed,{'center':[265,400],'size':[52,20]},20.);assert pair;head=next(b['head']for b in pair['bodies']if b['kind']=='filled')
 for path in sorted((ROOT/f'round56/flag-exclusion-{up}').glob('*.png')):
  from source_fast_flags import read as old_flag
  level=int(path.stem[-1]);im=cv2.imread(str(path),0);p=flag(im,head,staff,20.,bool(up));old=old_flag(im,head,staff,20.,bool(up));record(f'{up}_{path.stem}_no_wrong_level',p is None or not p['accepted']or p['level']==level,proof={'new':p,'old':old,'old_accepted_preserved':not(old and old['accepted'])or p==old})
  assert not(old and old['accepted'])or p==old
probes=json.loads((ROOT/'round60/actual-rail-diagnosis-v1.json').read_text());beam=next(p['beam']for p in probes if p['ids']==['h188','h174','h181']);p=rail(g,beam,u);record('actual_one_beam_parallel_unattached_slur',p is not None and p['count']==1,proof=p)
im=g.copy();cv2.rectangle(im,(1570,1487),(1580,1500),255,-1);p=rail(im,beam,u);record('erase_actual_rail_gap',p is None,im,p)
im=g.copy()
for a in beam['attacks']:
 x=round(a['stem_x']);cv2.rectangle(im,(x-3,1505),(x+3,1512),255,-1)
p=rail(im,beam,u);record('cut_actual_stem_paths',p is None,im,p)
(OUT/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'records':records},indent=2))
