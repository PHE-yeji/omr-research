import copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round43/voice-final/controls';OUT.mkdir(exist_ok=True);sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'round9')]
from source_paired_clock import plan
from source_joined_values import read as value
from source_paired_export import apply
from source_temporal_notes import read as temporal_notes,clef_events
from score_mapping import read_notes
from run_checks import schema
from lxml import etree
load=lambda p:json.loads(Path(p).read_text());run=ROOT/'round41/entrypoint-final';case=run/'baseline/page-03';folder=run/'page-03';image=case/'source.png';primary=case/'source.musicxml';tokens=case/'tokens.json';gray=cv2.imread(str(image),0);seg=load(folder/'augmented-segmentation.json');u=load(folder/'beam-graph.json')['unit'];base=load(ROOT/'round42/plan.json');assert len(base['proposals'])==1;p=base['proposals'][0];mi=p['measure'];assert mi==9 and p['complete_stream_lengths']==['4','4','4'];paired=p['paired_existing_roles'][0];shared=next(r for r in p['source_rows']if r['head_id']==paired['head_id']);short=next(r for r in p['source_rows']if r['value'].get('joined_stroke_proof'));hollow=next(r for r in p['hollow_seed_refinements']if any(q['head_id']==r['head_id']for q in p['source_rows']));rows=[]
def ok(name):
    rows.append({'name':name,'passed':True});(OUT/'progress.json').write_text(json.dumps(rows,indent=2));print(name,flush=True)
r=plan(image,primary,tokens,seg,u);assert len(r['proposals'])==1 and len(r['proposals'][0]['source_rows'])==20;ok('actual_source_three_complete_clocks_twenty_existing_notes')
assert len([r for r in p['source_rows']if r['head_id']==paired['head_id']])==2 and len(set(paired['existing_note_ordinals']))==2;ok('both_real_existing_roles_share_body_without_addition')
s=short['value']['stem'];assert s['actual_connected_pixels']>=2.4*u and s['strictly_connected_no_gap_fill']and s['minimum_spaces_unchanged']==2.4;ok('actual_complete_stroke_keeps_minimum_length')
hh=copy.deepcopy(short['head']);hh['center'][1]+=1;assert value(gray,hh,seg['staffs'][short['staff_index']],u)['type']=='quarter';ok('small_centroid_change_preserves_actual_joined_stroke_value')
assert hollow['complete_glyph_fit']['accepted']and hollow['complete_glyph_fit']['kind_margin']>.12;ok('complete_hollow_class_competes_with_filled_at_actual_scale')
variations={}
for direction in ['up','down']:
    role=next(r for r in paired['source_roles']if r['stem']['direction']==direction);ss=role['stem'];g=gray.copy();a,b=sorted([ss['head_y'],ss['free_y']]);g[round(a+.4*u):round(b-.4*u),round(ss['x']-.25*u):round(ss['x']+.25*u)]=255;variations[f'erase_shared_{direction}_stem']=g
g=gray.copy();x,y=shared['head']['center'];g[round(y-.6*u):round(y+.6*u),round(x-.8*u):round(x+.8*u)]=255;variations['erase_shared_head']=g
g=gray.copy();fy=round(s['free_y']);g[fy-8:fy+2,round(s['x']-.3*u):round(s['x']+.3*u)]=255;variations['complete_joined_stroke_below_minimum_rejects']=g
g=gray.copy();x,y=hollow['new_head']['center'];g[round(y-.6*u):round(y+.6*u),round(x-.8*u):round(x+.8*u)]=255;variations['erase_complete_hollow_body']=g
g=gray.copy();x,y=hollow['new_head']['center'];cv2.ellipse(g,(round(x),round(y)),(round(.4*u),round(.27*u)),-30,0,360,0,-1);variations['fill_real_hollow_core']=g
g=gray.copy();x,y,w,h=p['source_clef_events'][0]['proofs'][0]['box'];g[y-2:y+h+2,x-2:x+w+2]=255;variations['erase_actual_midbar_clef']=g
for j,r in enumerate(p['source_rests']):
    g=gray.copy();x,y,w,h=r['proof']['box'];g[y-2:y+h+2,x-2:x+w+2]=255;variations[f'erase_actual_overlapped_rest{j}']=g
g=gray.copy();rail=p['source_rails'][0]['actual_rail'];x=(rail['x_start']+rail['x_end'])/2;y=rail['slope']*x+rail['intercept'];g[round(y-.6*u):round(y+.6*u),round(x-.3*u):round(x+.3*u)]=255;variations['break_complete_fast_rail']=g
for name,g in variations.items():
    path=OUT/(name+'.png');cv2.imwrite(str(path),g);r=plan(path,primary,tokens,seg,u);(OUT/(name+'.json')).write_text(json.dumps(r,indent=2));assert not any(v['measure']==mi for v in r['proposals']),name;ok(name)
for filename in ['Bravura.otf','Leland.otf']:
    for level in [1,2,3,4]:
        im=Image.fromarray(gray);font=ImageFont.truetype(str(ROOT/'accidental-cnn/fonts'/filename),round(4*u));ImageDraw.Draw(im).text((s['x'],s['free_y']),chr(0xe241+2*(level-1)),font=font,fill=0,anchor='ls');assert value(np.asarray(im),short['head'],seg['staffs'][short['staff_index']],u)is None;ok(f'{filename}_flag{level}_blocks_joined_quarter')
duplicate=copy.deepcopy(seg);duplicate['heads'].append(copy.deepcopy(seg['heads'][paired['head_id']]));r=plan(image,primary,tokens,duplicate,u);assert not any(p['measure']==mi for p in r['proposals']);ok('duplicate_source_body_blocks_unique_two_role_ownership')
candidate=Path(load(ROOT/'round41/entrypoint-final/manifest.json')['pages'][2]['candidate']);positive=OUT/'positive.musicxml';r=apply(base,candidate,positive);assert len(r['changes'])==1 and len(r['changes'][0]['paired_existing_roles'])==1;schema().assertValid(etree.parse(str(positive)));ok('positive_schema_valid_twenty_notes_no_removed_rests')
root=ET.parse(positive).getroot();ee=clef_events(root)[(1,mi)];assert len(ee)==1 and ee[0]['onset']=='2'and ee[0]['clef']==('F',4,0);ok('actual_midbar_F_clef_remains_at_source_two_beats')
assert len(root.findall('part/measure')[mi-1].findall('note/pitch'))==20 and len(root.findall('part/measure')[mi-1].findall('note/rest'))==2;ok('all_existing_pitched_notes_and_two_real_rests_retained')
again=OUT/'again.musicxml';r=apply(base,positive,again);assert not r['changes']and positive.read_bytes()==again.read_bytes();ok('idempotent_replay_bytes')
def wrong_clef(m):m.find('attributes/clef/sign').text='G'
def add_attribute(m):
    a=ET.Element('attributes');t=ET.SubElement(a,'time');ET.SubElement(t,'beats').text='3';ET.SubElement(t,'beat-type').text='4';m.insert(0,a)
mutations=[('changed_pitch',lambda m:m.find('note/pitch/step').__setattr__('text','F')),('changed_type',lambda m:m.find('note/type').__setattr__('text','quarter')),('extra_note',lambda m:m.append(copy.deepcopy(m.find('note')))),('wrong_clef',wrong_clef),('new_meter',add_attribute),('new_direction',lambda m:ET.SubElement(m,'direction')),('changed_rest_type',lambda m:next(n for n in m.findall('note')if n.find('rest')is not None).find('type').__setattr__('text','eighth'))]
for name,fn in mutations:
    tree=ET.parse(candidate);fn(tree.findall('part/measure')[mi-1]);path=OUT/(name+'.musicxml');tree.write(path,encoding='utf-8',xml_declaration=True);out=OUT/(name+'-out.musicxml');r=apply(base,path,out);assert not r['changes']and path.read_bytes()==out.read_bytes(),name;ok(name+'_rejects_transaction')
stale=copy.deepcopy(base);stale['proposals'][0]['source_inputs'][0]['sha256']='0'*64
try:apply(stale,candidate,OUT/'stale.musicxml')
except AssertionError:ok('stale_source_rejected')
else:raise AssertionError('Stale image accepted')
tree=ET.parse(candidate);n=tree.findall('part/measure')[mi-1].find('note');ns=n.find('notations')
if ns is None:ns=ET.SubElement(n,'notations')
ET.SubElement(ns,'slur',type='start',number='9');path=OUT/'retained-expression.musicxml';tree.write(path,encoding='utf-8',xml_declaration=True);out=OUT/'retained-expression-out.musicxml';r=apply(base,path,out);assert r['changes']and any(n.get('number')=='9'for n in ET.parse(out).findall('part/measure/note/notations/slur'));ok('retained_expression_survives')
# Reordered XML voices do not move a physical clef back to earlier notes.
before=temporal_notes(ET.parse(candidate).getroot());source=temporal_notes(ET.parse(primary).getroot());key=lambda n:(n['staff'],n['voice'],n['onset'],n['duration'],n['step'],n['octave'])
a={key(n):n['clef']for n in before if n['measure']==mi};b={key(n):n['clef']for n in source if n['measure']==mi};assert a==b;linear=read_notes(ET.parse(candidate).getroot());assert any(n['clef']!=a[key(n)]for n in linear if n['measure']==mi);ok('temporal_clef_context_is_independent_of_XML_voice_order')
result={'passed':len(rows),'total':len(rows),'all_passed':True,'rows':rows};(OUT/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k!='rows'}))
