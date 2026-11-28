import copy,json,sys,cv2,numpy as np
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round44';sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_quantized_clock import value
from source_paired_clock import coupled_rails
from source_continuous_stacks import read as rails
from beam_graph import physical_line
load=lambda p:json.loads(Path(p).read_text());p=load(OUT/'counterstem-partition.json')['partition'];g=cv2.imread(str(ROOT/'round41/entrypoint-final/baseline/page-03/source.png'),0);seg=load(ROOT/'round41/entrypoint-final/page-03/augmented-segmentation.json');u=19.20551819813619
for stream in p['streams']:
 for r in stream:r['ordinal']=r['head_id']
proofs,covered=coupled_rails(g,[r for r in p['streams'][0]if not r['value'].get('flag')],u);covered.update(r['ordinal']for r in p['streams'][0]if r['value'].get('flag',{}).get('accepted'));fastpass=covered=={r['ordinal']for r in p['streams'][0]}
a,b=[r for r in p['streams'][1]if r['value']['beam_level']>0];sa,sb=a['value']['stem'],b['value']['stem'];line=physical_line((g<130).astype('uint8')*255,[sa['x'],sa['free_y'],sb['x'],sb['free_y']],u);proof=None
if line:
 beam={**line,'attacks':[{'stem_x':r['value']['stem']['x'],'heads':[{'head_id':r['head_id'],'head_center':r['head']['center'],'stem_x':r['value']['stem']['x'],'stem_direction':r['value']['stem']['direction']}]}for r in [a,b]]};proof=rails(g,beam,u)
dots=a['value']['value_proof']['dots'];assert len(dots)==1;erased=g.copy();x,y,w,h=dots[0];erased[y-1:y+h+1,x-1:x+w+1]=255;cv2.imwrite(str(OUT/'erased-slow-dot.png'),erased);vv=value(erased,a['head'],seg['staffs'][a['staff_index']],u);assert vv is not None and vv['type']=='eighth'and vv['dots']==0
result={'fast_all_source_rails_or_flags_covered':fastpass,'fast_proofs':proofs,'fast_covered_heads':sorted(covered),'slow_mixed_primary_line':line,'slow_mixed_primary_stack':proof,'actual_dot_box':dots[0],'actual_erased_dot_rereads_undotted_eighth':True,'source_erased_dot_value':vv,'secondary_hook_not_yet_proved':True,'candidate_not_modified':True,'diagnostic_only':True};(OUT/'source-details.json').write_text(json.dumps(result,indent=2));print(json.dumps({'fast_source_coverage_complete':fastpass,'slow_primary_count':None if proof is None else proof['count'],'actual_erased_dot_rereads_undotted_eighth':True,'hook_pending':True}))
