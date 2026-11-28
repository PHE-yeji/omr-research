import copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round38/controls';OUT.mkdir(exist_ok=True);sys.path[:0]=[str(ROOT/'round38'),str(ROOT/'round9')]
from source_shared_clock import plan
from export_shared_clock import apply
from run_checks import schema
from lxml import etree
run=ROOT/'round36/entrypoint-final';case=run/'baseline/page-01';folder=run/'page-01';image=case/'source.png';primary=case/'source.musicxml';tokens=case/'tokens.json';gray=cv2.imread(str(image),0);seg=json.loads((folder/'augmented-segmentation.json').read_text());u=json.loads((folder/'beam-graph.json').read_text())['unit'];base=json.loads((ROOT/'round38/alternating-plan.json').read_text());assert len(base['proposals'])==1;p=base['proposals'][0];assert p['measure']==12;new=next(r for r in p['source_rows']if r['new_source_role']);slow=next(r for r in p['source_rows']if r['baseline_ordinal']==new['baseline_ordinal']and not r['new_source_role']);flagged=next(r for r in p['source_rows']if r['value'].get('flag'));rows=[{'name':'actual_both_stem_roles_three_independent_complete_clocks','passed':True}]
variations={}
for name,role in [('erase_fast_stem',new),('erase_slow_opposite_stem',slow)]:
    g=gray.copy();s=role['value']['stem'];a,b=sorted([s['free_y'],s['head_y']]);g[round(a+.6*u):round(b-.6*u),round(s['x']-.25*u):round(s['x']+.25*u)]=255;variations[name]=g
g=gray.copy();x,y=new['head']['center'];g[round(y-.6*u):round(y+.6*u),round(x-.9*u):round(x+.9*u)]=255;variations['erase_shared_head']=g
g=gray.copy();x,y,w,h=flagged['value']['flag']['source_box'];g[y:y+h,x:x+w]=255;variations['erase_actual_flag']=g
rest=p['source_rests'][0];g=gray.copy();x,y,w,h=rest['proof']['box'];g[y-2:y+h+2,x-2:x+w+2]=255;variations['erase_complete_independent_rest']=g
for name,g in variations.items():
    f=OUT/(name+'.png');cv2.imwrite(str(f),g);r=plan(f,primary,tokens,seg,u);assert not any(v['measure']==12 for v in r['proposals']),name;rows.append({'name':name,'passed':True});(OUT/(name+'.json')).write_text(json.dumps(r,indent=2))
candidate=folder/'source.candidate.musicxml';target=OUT/'positive.musicxml';r=apply(base,candidate,target);assert len(r['changes'])==1;schema().assertValid(etree.parse(str(target)));assert len(ET.parse(target).findall('part/measure[12]/note/pitch'))==20;rows.append({'name':'one_source_proved_role_added_schema_valid','passed':True})
again=OUT/'again.musicxml';r=apply(base,target,again);assert not r['changes']and target.read_bytes()==again.read_bytes();rows.append({'name':'already_added_role_idempotent_bytes','passed':True})
for name,mutation in [('changed_pitch',lambda m:m.find('note/pitch/step').__setattr__('text','C')),('extra_note',lambda m:m.append(copy.deepcopy(m.find('note')))),('changed_type',lambda m:m.find('note/type').__setattr__('text','eighth'))]:
    r=ET.parse(candidate);mutation(r.findall('part/measure')[11]);f=OUT/(name+'.musicxml');r.write(f,encoding='utf-8',xml_declaration=True);out=OUT/(name+'-out.musicxml');a=apply(base,f,out);assert not a['changes'];assert f.read_bytes()==out.read_bytes();rows.append({'name':name+'_rejects_transaction','passed':True})
stale=copy.deepcopy(base);stale['proposals'][0]['source_inputs'][0]['sha256']='0'*64
try:apply(stale,candidate,OUT/'stale.musicxml')
except AssertionError:pass
else:raise AssertionError('Stale source accepted')
rows.append({'name':'stale_source_rejected','passed':True});result={'passed':len(rows),'total':12,'all_passed':len(rows)==12,'rows':rows};(OUT/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k!='rows'}))
