import copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round41/controls';OUT.mkdir(exist_ok=True);sys.path[:0]=[str(ROOT/'round41'),str(ROOT/'rhythm'),str(ROOT/'round9')]
from source_quantized_clock import plan
from source_quantized_values import read as value,stem
from source_local_rest import read as rest,absence
from source_quantized_export import apply
from score_mapping import read_notes
from run_checks import schema
from lxml import etree
load=lambda p:json.loads(Path(p).read_text());run=ROOT/'round40/entrypoint-final';case=run/'baseline/page-03';folder=run/'page-03';image=case/'source.png';primary=case/'source.musicxml';tokens=case/'tokens.json';gray=cv2.imread(str(image),0);seg=load(folder/'augmented-segmentation.json');u=load(folder/'beam-graph.json')['unit'];base=load(ROOT/'round41/plan.json');assert len(base['proposals'])==1;p=base['proposals'][0];mi=p['measure'];assert mi==10 and p['complete_stream_lengths']==['4','4','4'];q=next(r for r in p['source_rows']if r['value'].get('quantization_proof'));omitted=p['omitted_generator_rests'][0];rows=[]
def ok(name):
    rows.append({'name':name,'passed':True});(OUT/'progress.json').write_text(json.dumps(rows,indent=2));print(name,flush=True)
r=plan(image,primary,tokens,seg,u);assert len(r['proposals'])==1 and r['proposals'][0]['measure']==mi;ok('actual_source_complete_three_clocks')
ss=q['value']['stem'];assert abs(ss['connected_length_pixels']-2.4*u)<.5 and ss['connected_length_pixels']<2.4*u;ok('actual_stem_straddles_physical_cutoff_with_half_pixel_interval')
assert value(gray,q['head'],seg['staffs'][q['staff_index']],u)['type']=='quarter';ok('actual_bare_quarter_independently_read')
variations={}
g=gray.copy();x,y=q['head']['center'];g[round(y-.6*u):round(y+.6*u),round(x-.8*u):round(x+.8*u)]=255;variations['erase_quantized_head']=g
g=gray.copy();a,b=sorted([ss['free_y'],ss['head_y']]);g[round(a+.4*u):round(b-.4*u),round(ss['x']-.25*u):round(ss['x']+.25*u)]=255;variations['erase_quantized_stem']=g
g=gray.copy();fy=round(ss['free_y']);g[fy-2:fy+2,round(ss['x']-.3*u):round(ss['x']+.3*u)]=255;variations['shorter_than_half_pixel_interval_rejects']=g
g=gray.copy();x,y,w,h=p['source_rests'][0]['proof']['box'];g[y-2:y+h+2,x-2:x+w+2]=255;variations['erase_actual_eighth_rest']=g
g=gray.copy();x,y,w,h=omitted['independently_blank_region']['source_box'];cv2.rectangle(g,(x+8,y+90),(x+12,y+100),0,-1);variations['unknown_ink_in_generator_rest_region']=g
g=gray.copy();r=p['source_rails'][0]['actual_rail'];x=(r['x_start']+r['x_end'])/2;y=r['slope']*x+r['intercept'];g[round(y-.6*u):round(y+.6*u),round(x-.3*u):round(x+.3*u)]=255;variations['break_fast_rail']=g
g=gray.copy();r=next(r for r in p['source_rows']if r['value'].get('flag'));f=r['value']['flag'];x,y,w,h=f.get('source_box',f.get('actual_flag_box'));g[y:y+h,x:x+w]=255;variations['erase_independent_fast_flag']=g
g=gray.copy();r=next(r for r in p['source_rows']if r['staff']=='2'and r['ordinal']!=q['ordinal']and r['type']=='quarter');s=r['value']['stem'];a,b=sorted([s['free_y'],s['head_y']]);g[round(a+.4*u):round(b-.4*u),round(s['x']-.25*u):round(s['x']+.25*u)]=255;variations['erase_other_slow_stem']=g
for name,g in variations.items():
    path=OUT/(name+'.png');cv2.imwrite(str(path),g);r=plan(path,primary,tokens,seg,u);(OUT/(name+'.json')).write_text(json.dumps(r,indent=2));assert not any(v['measure']==mi for v in r['proposals']),name;ok(name)
for filename in ['Bravura.otf','Leland.otf']:
    for level in [1,2,3,4]:
        im=Image.fromarray(gray);font=ImageFont.truetype(str(ROOT/'accidental-cnn/fonts'/filename),round(4*u));ImageDraw.Draw(im).text((ss['x'],ss['free_y']),chr(0xe241+2*(level-1)),font=font,fill=0,anchor='ls');g=np.asarray(im);assert value(g,q['head'],seg['staffs'][q['staff_index']],u)is None;ok(f'{filename}_added_down_flag_level{level}_rejects_quarter')
point=omitted['token']['image_coordinates'];im=Image.fromarray(gray);font=ImageFont.truetype(str(ROOT/'accidental-cnn/fonts/Bravura.otf'),round(4*u));ImageDraw.Draw(im).text(tuple(point),chr(0xe4e7),font=font,fill=0,anchor='mm');g=np.asarray(im);path=OUT/'actual_rest_at_placeholder.png';cv2.imwrite(str(path),g);r=plan(path,primary,tokens,seg,u);assert not any(v['measure']==mi for v in r['proposals']);ok('actual_rest_ink_blocks_generated_placeholder_removal')
candidate=Path(load(ROOT/'round40/entrypoint-final/manifest.json')['pages'][2]['candidate']);positive=OUT/'positive.musicxml';r=apply(base,candidate,positive);assert len(r['changes'])==1 and sum(map(len,r['removed_unpitched_generator_rest_events'].values()))==1;schema().assertValid(etree.parse(str(positive)));ok('positive_one_generated_rest_removed_schema_valid')
again=OUT/'again.musicxml';r=apply(base,positive,again);assert not r['changes']and positive.read_bytes()==again.read_bytes();ok('idempotent_replay_bytes')
def protect_rest(m):
    n=next(n for n in m.findall('note')if n.find('rest')is not None and n.findtext('type')=='16th');ns=n.find('notations')
    if ns is None:ns=ET.SubElement(n,'notations')
    ET.SubElement(ns,'fermata')
def mid_clef(m):
    a=ET.Element('attributes');c=ET.SubElement(a,'clef',number='1');ET.SubElement(c,'sign').text='G';ET.SubElement(c,'line').text='2';m.insert(1,a)
def changed_meter(m):
    a=ET.Element('attributes');t=ET.SubElement(a,'time');ET.SubElement(t,'beats').text='3';ET.SubElement(t,'beat-type').text='4';m.insert(0,a)
mutations=[('changed_pitch',lambda m:m.find('note/pitch/step').__setattr__('text','F')),('changed_type',lambda m:m.find('note/type').__setattr__('text','eighth')),('extra_note',lambda m:m.append(copy.deepcopy(m.find('note')))),('protected_rest_content',protect_rest),('explicit_rest_attribute',lambda m:next(n for n in m.findall('note')if n.find('rest')is not None and n.findtext('type')=='16th').set('print-object','yes')),('changed_rest_type',lambda m:next(n for n in m.findall('note')if n.find('rest')is not None).find('type').__setattr__('text','quarter')),('new_direction',lambda m:ET.SubElement(m,'direction')),('changed_mid_measure_clef',mid_clef),('changed_meter',changed_meter)]
for name,fn in mutations:
    tree=ET.parse(candidate);fn(tree.findall('part/measure')[mi-1]);path=OUT/(name+'.musicxml');tree.write(path,encoding='utf-8',xml_declaration=True);out=OUT/(name+'-out.musicxml');r=apply(base,path,out);assert not r['changes']and path.read_bytes()==out.read_bytes(),name;ok(name+'_rejects_transaction')
stale=copy.deepcopy(base);stale['proposals'][0]['source_inputs'][0]['sha256']='0'*64
try:apply(stale,candidate,OUT/'stale.musicxml')
except AssertionError:ok('stale_source_rejected')
else:raise AssertionError('Stale image accepted')
tree=ET.parse(candidate);n=tree.findall('part/measure')[mi-1].find('note');ns=n.find('notations')
if ns is None:ns=ET.SubElement(n,'notations')
ET.SubElement(ns,'slur',type='start',number='9');path=OUT/'retained-expression.musicxml';tree.write(path,encoding='utf-8',xml_declaration=True);out=OUT/'retained-expression-out.musicxml';r=apply(base,path,out);assert r['changes']and any(n.get('number')=='9'for n in ET.parse(out).findall('part/measure/note/notations/slur'));ok('retained_expression_survives')
result={'passed':len(rows),'total':len(rows),'all_passed':True,'rows':rows};(OUT/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k!='rows'}))
