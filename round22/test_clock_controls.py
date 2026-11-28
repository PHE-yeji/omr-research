"""Actual pixel ablations for the new full source attack clock."""
import copy,json,sys,hashlib
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round22'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from mixed_attack_clock import plan
C=ROOT/'round20/first-inference/baseline/page-04';CACHE=ROOT/'round20/first-inference/page-04';OUT=ROOT/'round22/clock-controls';OUT.mkdir(exist_ok=True)
s=json.loads((ROOT/'round22/lobe-geometry/segmentation.json').read_text());b=json.loads((ROOT/'round22/lobe-geometry/beams.json').read_text());sp=json.loads((CACHE/'source-events.json').read_text())['octave_spans'];base=json.loads((ROOT/'round22/clock-v1/plan.json').read_text());p=base['proposals'][0];mi=p['measure'];im=cv2.imread(str(C/'source.png'),0);u=b['unit'];rows=[]
def run(name,image,expected):
    file=OUT/(name+'.png');cv2.imwrite(str(file),image);result=plan(file,C/'source.musicxml',C/'tokens.json',s,b,sp,ROOT/'accidental-cnn/experiment3/model.pt');accepted=any(v['measure']==mi for v in result['proposals']);r={'name':name,'expected':expected,'actual':accepted,'pass':accepted==expected,'actual_source_pixels':True,'reference_used':False};rows.append(r);print(json.dumps(r),flush=True)
run('unmodified-source',im,True)
for unit in p['units']:
    if unit.get('digit'):
        x,y,w,h=unit['digit']['box'];img=im.copy();img[y-2:y+h+2,x-2:x+w+2]=255;run('erase-source-tuplet-digit',img,False)
    if unit.get('flag'):
        x,y,w,h=unit['flag']['actual_flag_box'];img=im.copy();img[y-1:y+h+1,x-1:x+w+1]=255;run('erase-source-flag-'+str(unit['attacks'][0]['heads'][0]['head_id']),img,False)
for bid in sorted({unit['beam_id']for unit in p['units']if unit['beam_id']is not None}):
    unit=next(v for v in p['units']if v['beam_id']==bid);pr=unit['proof'];rail=pr['actual_rails'][0];x1,x2=pr['source_stem_span'];img=im.copy();cv2.line(img,(round(x1),round(rail['slope']*x1+rail['intercept'])),(round(x2),round(rail['slope']*x2+rail['intercept'])),255,round(rail['thickness']+3));run('erase-source-rail-'+str(bid),img,False)
for unit in p['units']:
    if not any(len(a['heads'])>1 for a in unit['attacks']):continue
    attack=unit['attacks'][len(unit['attacks'])//2];h=attack['heads'][-1];cx,cy=s['heads'][h['head_id']]['center'];img=im.copy();cv2.rectangle(img,(round(cx-.65*u),round(cy-.45*u)),(round(cx+.65*u),round(cy+.45*u)),255,-1);run('erase-chord-head-'+str(h['head_id']),img,False)
for h in p['recovered_heads']:
    cx,cy=s['heads'][h['head_id']]['center'];img=im.copy();cv2.rectangle(img,(round(cx-.65*u),round(cy-.45*u)),(round(cx+.65*u),round(cy+.45*u)),255,-1);run('erase-recovered-head-'+str(h['head_id']),img,False)
# Changing both time columns while holding model guesses constant is not a
# separate independent source signal; remove a real stem in an ordinary role.
unit=next(v for v in p['units']if v['beam_id']is not None and len(v['attacks'][0]['heads'])>1 and len(v['attacks'])==2);a=unit['attacks'][0];h=a['heads'][0];cx,cy=s['heads'][h['head_id']]['center'];sx=round(a['stem_x']);y2=round(unit['proof']['actual_rails'][0]['slope']*sx+unit['proof']['actual_rails'][0]['intercept']);mid=round((cy+y2)/2);img=im.copy();cv2.rectangle(img,(sx-3,mid-round(.35*u)),(sx+3,mid+round(.35*u)),255,-1);run('erase-backbone-chord-stem',img,False)
img=im.copy();img[:20,:20]=255;run('erase-empty-paper',img,True)
result={'tests':rows,'passed':sum(r['pass']for r in rows),'total':len(rows),'all_passed':all(r['pass']for r in rows)};(OUT/'results.json').write_text(json.dumps(result,indent=2));assert result['all_passed']
