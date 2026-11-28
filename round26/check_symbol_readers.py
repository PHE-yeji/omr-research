import json,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_flag_values import read as flag
from source_rest_values import read as rests
C=ROOT/'round20/first-inference/baseline/page-04';CACHE=ROOT/'round20/first-inference/page-04';s=json.loads((CACHE/'augmented-segmentation.json').read_text());b=json.loads((CACHE/'beam-graph.json').read_text());g=cv2.imread(str(C/'source.png'),0);u=b['unit'];OUT=ROOT/'round26/symbol-controls';OUT.mkdir(exist_ok=True);rows=[]
for mi in [1,5]:
    box=json.loads((ROOT/f'round26/measure{mi}-probe.json').read_text())['box'];found=[v for v in rests(g,box,u)if v['accepted']];expected=['64th','eighth']if mi==1 else['32nd'];rows.append({'name':f'actual-rests-measure-{mi}','pass':sorted(v['kind']for v in found)==sorted(expected),'source_rest_boxes':[v['box']for v in found]})
    for j,r in enumerate(found):
        im=g.copy();x,y,w,h=r['box'];im[y-2:y+h+2,x-2:x+w+2]=255;rr=[z for z in rests(im,box,u)if z['accepted']];still=any(abs(z['box'][0]-x)<u and abs(z['box'][1]-y)<u for z in rr);rows.append({'name':f'erase-rest-{mi}-{j}','pass':not still})
for mi in [1,5]:
    box=json.loads((ROOT/f'round26/measure{mi}-probe.json').read_text())['box'];found=rests(g,box,u);rows.append({'name':f'competing-accidentals-are-not-quarter-rests-{mi}','pass':not any(r['accepted']and r['kind']=='quarter'for r in found),'accidental_competitor_count':sum(r['kind'].startswith('symbol:')for r in found)})
h=s['heads'][120];staff=s['staffs'][2];base=flag(g,h,staff,u,False);assert base and base['accepted'];rows.append({'name':'actual-right-side-down-flag','pass':base['level']==1,'source_flag_box':base['actual_flag_box'],'margin':base['margin']})
x,y,w,hx=base['actual_flag_box'];im=g.copy();crop=im[y:y+hx,x:x+w].copy();im[y:y+hx,x:x+w]=255;rows.append({'name':'erased-right-down-flag','pass':not(flag(im,h,staff,u,False)or{}).get('accepted',False)})
sx=round(base['source_stem']['x']);left=sx-round(.2*u)-w;im[y:y+hx,left:left+w]=cv2.flip(crop,1);rows.append({'name':'left-only-false-flag-is-rejected','pass':not(flag(im,h,staff,u,False)or{}).get('accepted',False)})
rows.append({'name':'bare-dotted-quarter-is-not-a-flag','pass':not(flag(g,s['heads'][126],staff,u,False)or{}).get('accepted',False)})
result={'tests':rows,'passed':sum(r['pass']for r in rows),'total':len(rows),'all_passed':all(r['pass']for r in rows),'reference_used':False};(OUT/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));assert result['all_passed']
