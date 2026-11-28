import json,sys
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round60'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_crosschecked_staff_ruler import measured_lines
OUT=ROOT/'round60/ruler-controls-v1';OUT.mkdir(exist_ok=False);records=[]
def check(name,g,head,staff,u,positive,expected=None):
    q=measured_lines(g,head,staff,u);passed=(q is not None)==positive
    if q and expected is not None:passed=passed and max(abs(a-b)for a,b in zip(q['lines'][:5],expected))<.15*u
    row={'name':name,'passed':bool(passed),'accepted':q is not None};records.append(row);cv2.imwrite(str(OUT/(name+'.png')),g);(OUT/(name+'.json')).write_text(json.dumps(q,indent=2));(OUT/'progress.json').write_text(json.dumps(records,indent=2));print(json.dumps(row),flush=True);assert passed,name
for u in[16,20,24]:
    head={'center':[500,300+2.5*u],'size':[u,.8*u]};staff={'points':[{'source_lines':[[x,300+j*u]for j in range(5)]}for x in[50,950]]}
    g=np.full((700,1000),255,np.uint8)
    for j in range(5):cv2.line(g,(50,300+j*u),(950,300+j*u),0,2)
    cv2.ellipse(g,(500,round(300+2.5*u)),(round(.55*u),round(.35*u)),-20,0,360,0,-1)
    expected=[300+j*u for j in range(5)];check(f'u{u}_five_true_lines',g,head,staff,u,True,expected)
    im=g.copy();cv2.line(im,(50,round(300+u-.28*u)),(950,round(300+u-.28*u)),0,2);check(f'u{u}_near_parallel_sixth_stroke',im,head,staff,u,True,expected)
    im=g.copy();im[round(300+u-.15*u):round(300+u+.15*u)+1]=255;check(f'u{u}_missing_second_line',im,head,staff,u,False)
    im=g.copy();cv2.rectangle(im,(50,round(300+u-.25*u)),(950,round(300+u+.25*u)),0,-1);check(f'u{u}_broad_band_not_thin_staff',im,head,staff,u,False)
    im=np.full_like(g,255)
    for j in range(5):cv2.line(im,(460,300+j*u),(540,300+j*u),0,2)
    check(f'u{u}_short_fragments_not_long_lines',im,head,staff,u,False)
    im=g.copy();im[round(300+u-.15*u):round(300+u+.15*u)+1]=255;cv2.line(im,(50,round(300+u+.28*u)),(950,round(300+u+.28*u)),0,2);check(f'u{u}_wrong_line_dragging_global_fit',im,head,staff,u,False)
    im=np.full_like(g,255)
    for j in range(5):
        cv2.line(im,(50,300+j*u),(950,300+j*u),0,1);cv2.line(im,(50,round(300+j*u+.36*u)),(950,round(300+j*u+.36*u)),0,1)
    check(f'u{u}_two_complete_rulers_ambiguous',im,head,staff,u,False)
m=json.loads((ROOT/'round59/actual-complete-schumann-v2/manifest.json').read_text());r=m['pages'][0];case=Path(r['case']);stage=Path(r['candidate_before_complete_lane']).parent;s=json.loads((stage/'augmented-segmentation.json').read_text());u=json.loads((stage/'beam-graph.json').read_text())['unit'];g=cv2.imread(str(case/'source.png'),0)
for hid in[165,169,174,180,181,182,188]:check(f'actual_h{hid}_slur_competes',g,s['heads'][hid],s['staffs'][3],u,True)
(OUT/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'records':records},indent=2))
