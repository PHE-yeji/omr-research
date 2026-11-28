"""Real complete-document positive and actual-source counterexamples."""
import copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cv2
import numpy as np
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'round62'),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts'),str(R/'round9')]
from source_document_volta import plan,piece_spans,terminal_bar
from source_document_volta_export import apply
from source_volta_continuation_shapes import read as brackets
from source_document_ties import sha
from run_checks import schema
from lxml import etree
O=R/'round62/controls-v2';O.mkdir(exist_ok=False);base=json.loads((R/'round62/satie-plan-v1.json').read_text());pages=base['pages'];candidate=Path(base['candidate']);records=[]
def record(name,ok):
 records.append({'name':name,'passed':bool(ok)});(O/'progress.json').write_text(json.dumps(records,indent=2));print(records[-1],flush=True);assert ok,name
p=plan(pages,candidate);record('complete_source_replay_exact_persisted_plan',p==base)
out=O/'positive.musicxml';z=apply(base,candidate,out);schema().assertValid(etree.parse(str(out)));record('complete_real_positive_schema_and_exact_output',len(z['changes'])==1 and out.read_bytes()==(R/'round62/satie-development-v1.musicxml').read_bytes())
out2=O/'again.musicxml';z=apply(base,out,out2);record('persisted_plan_idempotent_bytes',not z['changes']and out2.read_bytes()==out.read_bytes())
chain=base['proposals'][0]['source_chain'];source={}
for row in pages:
 c=Path(row['case']);source[row['page']]=(cv2.imread(str(c/'source.png'),0),json.loads((c/'segmentation.json').read_text()))
# Independent source images are scanned afresh; no forged plan is allowed to
# stand in for an altered source. Document image mutations are tested below
# using complete copied baseline records with updated explicit source hashes.
for index in range(len(chain)):
 item=chain[index];g,seg=source[item['page']];si=item['staff_index'];up,lo=seg['staffs'][si:si+2];piece=item['piece'];x,y,w,h=piece['box'];u=piece['unit'];cases=[]
 im=g.copy();cv2.rectangle(im,(x+w//2-4,y-3),(x+w//2+4,y+h+3),255,-1);cases.append(('cut_bracket_line',im))
 im=g.copy();a,b,c,d=piece['label_box'];cv2.rectangle(im,(a-2,b-2),(a+c+2,b+d+2),255,-1);cases.append(('erase_whole_number',im))
 im=g.copy();a,b,c,d=piece['label_box'];cv2.rectangle(im,(a-2,b-2),(a+c+2,b+d+2),255,-1);font=ImageFont.truetype('C:/Windows/Fonts/timesbd.ttf',round(2*u));text='(3)'if index else'3';box=font.getbbox(text);ImageDraw.Draw((pil:=Image.fromarray(im))).text((a-box[0],b-box[1]),text,font=font,fill=0);cases.append(('replace_number_with3',np.array(pil)))
 if index==0:
  im=g.copy();cv2.rectangle(im,(x-3,y+h+2),(x+4,round(y+1.5*u)),255,-1);cases.append(('erase_actual_left_hook',im))
 else:
  im=g.copy();a,b,c,d=piece['label_box'];cv2.rectangle(im,(a-2,b-2),(a+round(.22*c),b+d+2),255,-1);cv2.rectangle(im,(a+round(.78*c),b-2),(a+c+2,b+d+2),255,-1);cases.append(('erase_continuation_parentheses',im))
  im=g.copy();cv2.line(im,(x,y+3),(x,round(y+1.3*u)),0,2);cases.append(('new_hook_is_a_new_start_not_continuation',im))
  end=piece['source_bar_boundaries'][-1];bar=end['members'][-1];a,b,c,d=bar['source_box'];im=g.copy();cv2.rectangle(im,(a-2,b),(a+c+2,b+d),255,-1);cases.append(('erase_terminal_heavy_bar',im))
 for name,image in cases:
  name=f'piece{index}_{name}';path=O/(name+'.png');cv2.imwrite(str(path),image);proof=brackets(image,up,lo);system={'unit':proof['unit'],'bars':proof['bars'],'spans':item['span']['source_spans']};matching=[q for q in proof['rows']if q['label']['accepted']and q['label']['number']==base['proposals'][0]['ending_number']and q['label']['parenthesized']==bool(index)and q['source_line_continuous']and (q['left_hook_support']>.8 if index==0 else q['left_hook_support']<.3)and piece_spans(system,q)is not None]
  if name.endswith('erase_terminal_heavy_bar'):passed=not any(terminal_bar(q,proof['unit'])for q in proof['bars'])
  else:passed=not matching
  (O/(name+'.json')).write_text(json.dumps(proof,indent=2));record(name,passed)
for name,mutate in [
 ('forged_final_measure',lambda q:q['proposals'][0].__setitem__('end_measure',46)),
 ('forged_ending_number',lambda q:q['proposals'][0].__setitem__('ending_number','3')),
 ('forged_continuation_number_proof',lambda q:q['proposals'][0]['source_chain'][1]['piece']['label'].__setitem__('number','3')),
 ('forged_source_bar_extent',lambda q:q['proposals'][0]['source_chain'][1]['span']['end_boundary'].__setitem__('max_x',9999)),
 ]:
 q=copy.deepcopy(base);mutate(q);target=O/(name+'.musicxml');z=apply(q,candidate,target);record(name,not z['changes']and target.read_bytes()==candidate.read_bytes())
for name,mutate in [
 ('unclosed_first_ending_does_not_authorize',lambda root:root.findall('part/measure')[38].find('barline/ending').set('type','start')),
 ('missing_prior_backward_repeat_refuses',lambda root:root.findall('part/measure')[38].find('barline').remove(root.findall('part/measure')[38].find('barline/repeat'))),
 ('existing_terminal_close_preserved',lambda root:ET.SubElement(root.findall('part/measure')[-1].find('barline'),'ending',number='2',type='stop')),
 ]:
 root=ET.parse(candidate).getroot();mutate(root);newpages=copy.deepcopy(pages);measures=root.findall('part/measure');offset=0
 for row in newpages:
  rr=ET.parse(row['candidate']).getroot();n=len(rr.findall('part/measure'));rr.find('part')[:]=copy.deepcopy(measures[offset:offset+n]);offset+=n;path=O/f'{name}-page{row["page"]}.musicxml';ET.ElementTree(rr).write(path,encoding='utf-8',xml_declaration=True);row['candidate']=str(path)
 path=O/(name+'-input.musicxml');ET.ElementTree(root).write(path,encoding='utf-8',xml_declaration=True);q=plan(newpages,path);record(name,not q['proposals'])
for name,pp in [('incomplete_page_list',[pages[0]]),('reversed_page_list',list(reversed(pages)))]:
 refused=False
 try:plan(pp,candidate)
 except AssertionError:refused=True
 record(name,refused)
record('all_original_inputs_and_first_candidate_unchanged',all(sha(q['path'])==q['sha256']for q in base['source_inputs']))
(O/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'records':records},indent=2))
