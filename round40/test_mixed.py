import copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round40/controls';OUT.mkdir(exist_ok=True);sys.path[:0]=[str(ROOT/'round40'),str(ROOT/'rhythm'),str(ROOT/'round9')]
from source_mixed_clock import plan
from source_mixed_export import apply,signature
from score_mapping import read_notes
from source_mixed_lobes import augment,fit
from run_checks import schema
from lxml import etree
load=lambda p:json.loads(Path(p).read_text());run=ROOT/'round39/entrypoint-final';case=run/'baseline/page-02';folder=run/'page-02';image=case/'source.png';primary=case/'source.musicxml';tokens=case/'tokens.json';gray=cv2.imread(str(image),0);seg=load(folder/'augmented-segmentation.json');u=load(folder/'beam-graph.json')['unit'];base=load(ROOT/'round40/plan.json');p=next(p for p in base['proposals']if p['measure']==1);assert len(base['proposals'])==1 and p['complete_stream_lengths']==['4','4','4'];new=next(r for r in p['source_rows']if r['baseline_ordinal']is None);mixed=p['mixed_lobe_evidence'][0];rows=[]
def ok(name):
    rows.append({'name':name,'passed':True});print(name,flush=True);(OUT/'progress.json').write_text(json.dumps(rows,indent=2))
r=plan(image,primary,tokens,seg,u);assert len(r['proposals'])==1 and len(r['proposals'][0]['source_rows'])==24;ok('actual_source_full_inventory_three_independent_clocks')
assert all(b['fit']['visible_fraction']>.55 and b['fit']['kind_margin']>.12 for b in mixed['bodies']);ok('both_glyph_classes_have_real_visible_support_and_competitors')
variations={}
for name,body in [('erase_hollow_body',mixed['bodies'][0]),('erase_filled_body',mixed['bodies'][1])]:
    g=gray.copy();x,y=body['head']['center'];g[round(y-.55*u):round(y+.55*u),round(x-.65*u):round(x+.65*u)]=255;variations[name]=g
g=gray.copy();x,y=mixed['bodies'][0]['head']['center'];cv2.ellipse(g,(round(x),round(y)),(round(.38*u),round(.25*u)),-30,0,360,0,-1);variations['fill_real_hollow_core']=g
for name,body in [('erase_up_stem',mixed['bodies'][1]),('erase_down_stem',mixed['bodies'][0])]:
    g=gray.copy();s=body['sole_stem'];a,b=sorted([s['head_y'],s['free_y']]);g[round(a+.4*u):round(b-.4*u),round(s['x']-.25*u):round(s['x']+.25*u)]=255;variations[name]=g
g=gray.copy();x,y=new['head']['center'];g[round(y-.6*u):round(y+.6*u),round(x-.8*u):round(x+.8*u)]=255;variations['erase_recovered_unowned_head']=g
g=gray.copy();x,y,w,h=new['source_accidental_carry']['glyph']['box'];g[y-2:y+h+2,x-2:x+w+2]=255;variations['erase_actual_prior_natural_carry']=g
g=gray.copy();x,y,w,h=new['empty_new_accidental_slot']['source_box'];cv2.rectangle(g,(x+1,y+10),(x+3,y+18),0,-1);variations['unknown_ink_in_new_accidental_slot']=g
g=gray.copy();r=p['source_rails'][0]['actual_rail'];sx=(r['x_start']+r['x_end'])/2;sy=r['slope']*sx+r['intercept'];g[round(sy-.6*u):round(sy+.6*u),round(sx-.3*u):round(sx+.3*u)]=255;variations['break_complete_fast_rail']=g
g=gray.copy();r=next(r for r in p['source_rows']if r['role']==1 and r['type']=='eighth');s=r['value']['stem'];a,b=sorted([s['head_y'],s['free_y']]);g[round(a+.4*u):round(b-.4*u),round(s['x']-.25*u):round(s['x']+.25*u)]=255;variations['erase_independent_slow_stem']=g
for name,g in variations.items():
    path=OUT/(name+'.png');cv2.imwrite(str(path),g);r=plan(path,primary,tokens,seg,u);(OUT/(name+'.json')).write_text(json.dumps(r,indent=2));assert not any(p['measure']==1 for p in r['proposals']),name;ok(name)
duplicate=copy.deepcopy(seg);duplicate['heads'].append(copy.deepcopy(seg['heads'][mixed['old_head_id']]));r=plan(image,primary,tokens,duplicate,u);assert not any(p['measure']==1 for p in r['proposals']);ok('duplicate_blob_blocks_unique_split')
blank=OUT/'blank.png';cv2.imwrite(str(blank),gray*0+255);assert not plan(blank,primary,tokens,seg,u)['proposals'];ok('blank_source_proposes_nothing')
candidate=Path(load(ROOT/'round39/entrypoint-final/manifest.json')['pages'][1]['candidate']);positive=OUT/'positive.musicxml';a=apply(base,candidate,positive);assert len(a['changes'])==1 and len(a['changes'][0]['removed_baseline_ordinals'])==2 and len(a['changes'][0]['added_source_heads'])==1;schema().assertValid(etree.parse(str(positive)));ok('guarded_export_two_surplus_one_source_head_schema_valid')
again=OUT/'again.musicxml';a=apply(base,positive,again);assert not a['changes']and positive.read_bytes()==again.read_bytes();ok('idempotence_bytes_preserved')
def surplus_annotation(m):
    # The normalizer can reorder different voices. Bind by the complete
    # exact baseline event signature, not the XML child position.
    original=read_notes(ET.parse(primary).getroot());current=read_notes(ET.parse(candidate).getroot());wanted=signature(original[p['removed_note_ordinals'][0]]);matches=[i for i,n in enumerate(current)if signature(n)==wanted];assert len(matches)==1
    n=m.findall('note')[matches[0]];ns=n.find('notations')
    if ns is None:ns=ET.SubElement(n,'notations')
    ET.SubElement(ns,'slur',type='start',number='1')
mutations=[('changed_pitch',lambda m:m.find('note/pitch/step').__setattr__('text','F')),('added_note',lambda m:m.append(copy.deepcopy(m.find('note')))),('changed_type',lambda m:m.find('note/type').__setattr__('text','16th')),('protected_surplus_annotation',surplus_annotation),('added_direction',lambda m:ET.SubElement(m,'direction')),('added_rest',lambda m:ET.SubElement(m.find('note'),'rest'))]
for name,fn in mutations:
    tree=ET.parse(candidate);fn(tree.findall('part/measure')[0]);path=OUT/(name+'.musicxml');tree.write(path,encoding='utf-8',xml_declaration=True);out=OUT/(name+'-out.musicxml');r=apply(base,path,out);assert not r['changes']and path.read_bytes()==out.read_bytes(),name;ok(name+'_rejects_transaction')
tree=ET.parse(candidate);n=tree.find('part/measure/note');ns=n.find('notations')
if ns is None:ns=ET.SubElement(n,'notations')
ET.SubElement(ns,'slur',type='start',number='9');path=OUT/'retained-expression.musicxml';tree.write(path,encoding='utf-8',xml_declaration=True);out=OUT/'retained-expression-out.musicxml';r=apply(base,path,out);assert r['changes']and any(n.get('number')=='9'for n in ET.parse(out).findall('part/measure/note/notations/slur'));ok('surviving_expression_preserved')
stale=copy.deepcopy(base);stale['proposals'][0]['source_inputs'][0]['sha256']='0'*64
try:apply(stale,candidate,OUT/'stale.musicxml')
except AssertionError:ok('stale_source_rejected')
else:raise AssertionError('Stale source accepted')
try:plan(blank,primary,tokens,seg,u,cached_seg=load(ROOT/'round40/segmentation.json'))
except AssertionError:ok('wrong_image_cached_geometry_rejected')
else:raise AssertionError('Wrong cached image accepted')
result={'passed':len(rows),'total':len(rows),'all_passed':True,'rows':rows};(OUT/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k!='rows'}))
