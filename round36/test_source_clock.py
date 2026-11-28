import copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round36/controls';OUT.mkdir(exist_ok=True);sys.path[:0]=[str(ROOT/'round36'),str(ROOT/'round9')]
from source_alternating_clock import plan
from export_alternating_clock import apply
from run_checks import schema
from lxml import etree
run=ROOT/'round34/unseen-new-work/first-inference';case=run/'baseline/page-01';folder=run/'page-01';image=case/'source.png';primary=case/'source.musicxml';tokens=case/'tokens.json';gray=cv2.imread(str(image),0);seg=json.loads((folder/'augmented-segmentation.json').read_text());u=json.loads((folder/'beam-graph.json').read_text())['unit'];base=json.loads((ROOT/'round36/alternating-plan.json').read_text());assert [p['measure']for p in base['proposals']]==[15,17];positive=next(p for p in base['proposals']if p['measure']==15);rows=[]
rows.append({'name':'actual_complete_three_role_clock','passed':True,'measures':[15,17],'all_lengths':positive['complete_stream_lengths']})
fast=next(r for r in positive['source_rows']if r['value']['beam_level']>0);held=next(r for r in positive['source_rows']if r['type']=='half'and r['staff']=='1');dotted=next(r for r in positive['source_rows']if r['dots']);rest=next(r for r in positive['source_rests']if r['staff']=='2');rail=positive['source_rails'][0]['actual_rail'];anchor=positive['source_barlines'][1]
variants={}
g=gray.copy();sx=fast['value']['stem']['x'];a,b=sorted([fast['value']['stem']['head_y'],fast['value']['stem']['free_y']]);g[round(a+u):round(b-u),round(sx-.25*u):round(sx+.25*u)]=255;variants['erase_fast_stem']=g
g=gray.copy();x,y=fast['head']['center'];g[round(y-.6*u):round(y+.6*u),round(x-.9*u):round(x+.9*u)]=255;variants['erase_actual_head']=g
g=gray.copy();x0,x1=rail['x_start'],rail['x_end'];x=(x0+x1)/2;y=rail['slope']*x+rail['intercept'];g[round(y-1.3*u):round(y+1.3*u),round(x-.5*u):round(x+.5*u)]=255;variants['erase_actual_pair_rails']=g
g=gray.copy();dot=dotted['value']['dot_boxes'][0];x,y,w,h=dot;g[y-2:y+h+2,x-2:x+w+2]=255;variants['erase_source_augmentation_dot']=g
g=gray.copy();x,y,w,h=rest['proof']['box'];g[y-2:y+h+2,x-2:x+w+2]=255;variants['erase_overlapped_rest_visible_ink']=g
g=gray.copy();x,y=held['head']['center'];cv2.ellipse(g,(round(x),round(y)),(round(.55*u),round(.28*u)),-25,0,360,0,-1);variants['fill_open_held_head']=g
g=gray.copy();x,y,w,h=anchor['source_box'];g[y:y+h,round(x-u):round(x+w+1.5*u)]=255;variants['erase_all_source_endpoint_barline_strokes']=g
for name,g in variants.items():
    p=OUT/(name+'.png');cv2.imwrite(str(p),g);r=plan(p,primary,tokens,seg,u);assert not any(q['measure']==15 for q in r['proposals']),name;rows.append({'name':name,'passed':True,'remaining_measures':[q['measure']for q in r['proposals']]});(OUT/(name+'.json')).write_text(json.dumps(r,indent=2))
current=folder/'source.candidate.musicxml';target=OUT/'positive.musicxml';audit=apply(base,current,target);assert [r['measure']for r in audit['changes']]==[15,17];schema().assertValid(etree.parse(str(target)));rows.append({'name':'actual_candidate_schema_and_content_preserved','passed':True})
again=OUT/'idempotent.musicxml';idem=apply(base,target,again);assert not idem['changes']and target.read_bytes()==again.read_bytes();rows.append({'name':'already_correct_candidate_bytes_preserved','passed':True})
for name,edit in [('changed_pitch',lambda m:m.find('note/pitch/step').__setattr__('text','C')),('extra_note',lambda m:m.append(copy.deepcopy(m.find('note')))),('changed_written_type',lambda m:m.find('note/type').__setattr__('text','eighth')),('changed_rest_duration',lambda m:next(n for n in m.findall('note')if n.find('rest')is not None).find('duration').__setattr__('text','8'))]:
    root=ET.parse(current);edit(root.findall('part/measure')[14]);p=OUT/(name+'.musicxml');root.write(p,encoding='utf-8',xml_declaration=True);out=OUT/(name+'-out.musicxml');r=apply(base,p,out);assert not any(c['measure']==15 for c in r['changes']);rows.append({'name':name+'_measure_rejected','passed':True})
root=ET.parse(current);m=root.findall('part/measure')[14];note=m.find('note');notations=note.find('notations')
if notations is None:notations=ET.SubElement(note,'notations')
art=ET.SubElement(notations,'articulations');ET.SubElement(art,'tenuto');p=OUT/'protected-expression.musicxml';root.write(p,encoding='utf-8',xml_declaration=True);out=OUT/'protected-expression-out.musicxml';r=apply(base,p,out);assert ET.parse(out).find('part/measure[15]/note/notations/articulations/tenuto')is not None or ET.parse(out).find('.//tenuto')is not None;rows.append({'name':'current_expression_content_preserved','passed':True})
stale=copy.deepcopy(base);stale['proposals'][0]['source_inputs'][0]['sha256']='0'*64
try:apply(stale,current,OUT/'stale-out.musicxml')
except AssertionError:pass
else:raise AssertionError('stale plan accepted')
rows.append({'name':'stale_source_plan_rejected','passed':True});result={'passed':len(rows),'total':16,'all_passed':len(rows)==16,'rows':rows};(OUT/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k!='rows'}))
