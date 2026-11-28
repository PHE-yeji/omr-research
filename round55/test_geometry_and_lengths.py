import copy,json,sys
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round55'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_staff_grid_prefix import extend
from source_ruler_pitch import read as pitch
from source_missing_body import complete_lengths
OUT=ROOT/'round55/geometry-controls-v2';OUT.mkdir(exist_ok=False);records=[]
def record(name,passed):records.append({'name':name,'passed':bool(passed)});assert passed,name
case=ROOT/'round53/actual-complete-schumann/baseline/page-01';g=cv2.imread(str(case/'source.png'),0);original=json.loads((case/'segmentation.json').read_text());before=copy.deepcopy(original);seg,audit=extend(g,original);record('actual_all_five_lines_prefix_extended',len(audit['changes'])==1 and original==before)
for change in audit['changes']:
    si=change['staff_index'];record('both_staff_original_samples_retained',seg['staffs'][si]['points'][change['added_samples']:]==original['staffs'][si]['points']and all(seg['staffs'][j]==original['staffs'][j]for j in range(len(original['staffs']))if j!=si));x=(change['old_start']+change['new_start'])/2;u=(change['proof']['actual_lines'][-1]-change['proof']['actual_lines'][0])/4
    for i,y in enumerate(change['proof']['actual_lines']):
        im=g.copy();im[round(y-.25*u):round(y+.25*u)+1,round(x-.5*u):round(x+.5*u)+1]=255;ss,aa=extend(im,original);cv2.imwrite(str(OUT/f'erase_prefix_line{i}.png'),im);record('erase_any_prefix_line_'+str(i),not aa['changes']and ss==original)
p=json.loads((ROOT/'round55/page2-missing-plan-v6.json').read_text())['proposals'][0];r=next(r for r in p['source_rows']if r['id']=='h32');case=ROOT/'round53/actual-complete-schumann/baseline/page-02';g=cv2.imread(str(case/'source.png'),0);seg=json.loads((case/'segmentation.json').read_text());staff=seg['staffs'][r['staff_index']];head=r['head'];u=p['unit'];rr=pitch(g,head,staff,('G',2,0),u);record('actual_five_line_ruler_corrects_spurious_ledger_refit',rr is not None and rr['index']==24)
x,y=head['center'];im=g.copy();cv2.line(im,(round(x-u),round(y-.4*u)),(round(x+u),round(y-.4*u)),0,2);q=pitch(im,head,staff,('G',2,0),u);record('off_lattice_ledger_does_not_shift_pitch',q is None or q['index']==rr['index'])
line=rr['actual_ruler_proof']['proofs'][0];im=g.copy();im[round(line['y']-.25*u):round(line['y']+.25*u)+1,round(x-5*u):round(x+5*u)]=255;q=pitch(im,head,staff,('G',2,0),u);record('missing_long_staff_stroke_refused',q is None)
attacks=[a for s in p['source_streams']for a in s['attacks']];solutions,proof=complete_lengths(attacks,u);record('unique_source_length_four_competes_all_lane_counts',len(solutions)==1 and str(solutions[0][0])=='4'and not any(t['length']=='8'and t['all_source_columns_agree']for t in proof['tested_lengths']))
missing=p['missing_ids'][0];aa=[a for a in attacks if missing not in a['heads']];record('missing_actual_quarter_breaks_complete_length',not complete_lengths(aa,u)[0]);aa=copy.deepcopy(attacks);next(a for a in aa if missing in a['heads'])['duration']='2';record('unproved_duration_not_balanced_into_clock',not complete_lengths(aa,u)[0]);aa=copy.deepcopy(attacks);next(a for a in aa if missing in a['heads'])['column_x']=next(a['column_x']for a in aa if a['staff']=='2'and len(a['heads'])>1);record('conflicting_source_column_not_forced',not complete_lengths(aa,u)[0])
(OUT/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'total':len(records),'records':records},indent=2));print('passed',len(records))

