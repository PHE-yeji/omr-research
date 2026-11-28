import ast
import copy
import json
import sys
import xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path

R=Path(__file__).resolve().parents[1];O=R/'round67/tie-order-controls-v1';O.mkdir(exist_ok=False);sys.path[:0]=[str(R/'round67'),str(R/'round9'),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_verified_tie_order import plan,apply,sequence
from run_checks import schema
from lxml import etree
records=[]
def check(name,ok):
 records.append({'name':name,'passed':bool(ok)});(O/'progress.json').write_text(json.dumps(records,indent=2));print(records[-1],flush=True);assert ok,name
root=ET.fromstring('<score-partwise version="4.0"><part-list><score-part id="P1"><part-name>Piano</part-name></score-part></part-list><part id="P1"/></score-partwise>')
for i,types in enumerate([['start'],['start','stop'],['stop']],1):
 m=ET.SubElement(root.find('part'),'measure',number=str(i))
 if i==1:
  attributes=ET.SubElement(m,'attributes');ET.SubElement(attributes,'divisions').text='1';time=ET.SubElement(attributes,'time');ET.SubElement(time,'beats').text='1';ET.SubElement(time,'beat-type').text='4';clef=ET.SubElement(attributes,'clef');ET.SubElement(clef,'sign').text='G';ET.SubElement(clef,'line').text='2'
 n=ET.SubElement(m,'note');pitch=ET.SubElement(n,'pitch');ET.SubElement(pitch,'step').text='C';ET.SubElement(pitch,'octave').text='4';ET.SubElement(n,'duration').text='1'
 for t in types:ET.SubElement(n,'tie',type=t)
 ET.SubElement(n,'voice').text='1';ET.SubElement(n,'type').text='quarter';ET.SubElement(n,'staff').text='1';notation=ET.SubElement(n,'notations')
 for t in types:ET.SubElement(notation,'tied',type=t)
def write(name,tree):
 p=O/(name+'.musicxml');ET.ElementTree(tree).write(p,encoding='utf-8',xml_declaration=True);return p
candidate=write('original',root);before=candidate.read_bytes();p=plan(candidate);check('one_existing_three_note_chain',len(p['proposals'])==1 and p['proposals'][0]['reorder_existing_tags']==['tie','tied'])
target=O/'positive.musicxml';audit=apply(p,candidate,target);schema().assertValid(etree.parse(str(target)));check('positive_schema_and_exact_tag_reorder',len(audit['changes'])==1 and not audit['withheld']and all([q.get('type')for q in ET.parse(target).findall(path)]==['stop','start']for path in ['part/measure[2]/note/tie','part/measure[2]/note/notations/tied']))
tree=ast.parse((R/'round45/audit_midi.py').read_text());scope={};exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,(ast.Import,ast.ImportFrom))or isinstance(n,ast.FunctionDef)and n.name=='native'],type_ignores=[]),'independent-midi','exec'),scope)
old,_,_=scope['native'](candidate.read_text());new,_,_=scope['native'](target.read_text());check('independent_actual_midi_sustains_three_beats',sum(new.values())==1 and list(new)==[(60,F(0),F(359,120))]and new!=old)
second=O/'same-plan.musicxml';z=apply(p,target,second);check('same_plan_idempotent_exact_bytes',not z['changes']and second.read_bytes()==target.read_bytes());check('fresh_plan_idempotent',not plan(target)['proposals'])
def refuse(name,mutate):
 r=copy.deepcopy(root);mutate(r);source=write(name,r);q=plan(source);out=O/(name+'-output.musicxml');z=apply(q,source,out);check(name,not q['proposals']and not z['changes']and out.read_bytes()==source.read_bytes())
refuse('no_inference_without_outgoing_tie',lambda r:r.findall('part/measure')[2].find('note').remove(r.findall('part/measure')[2].find('note/tie')))
refuse('missing_incoming_visible_link_veto',lambda r:r.findall('part/measure')[0].find('note/notations').remove(r.findall('part/measure')[0].find('note/notations/tied')))
refuse('different_next_written_pitch_veto',lambda r:setattr(r.findall('part/measure')[2].find('note/pitch/step'),'text','D'))
refuse('different_next_voice_veto',lambda r:setattr(r.findall('part/measure')[2].find('note/voice'),'text','2'))
refuse('repeat_boundary_veto',lambda r:ET.SubElement(ET.SubElement(r.findall('part/measure')[1],'barline',location='right'),'repeat',direction='backward'))
refuse('alternate_ending_veto',lambda r:ET.SubElement(ET.SubElement(r.findall('part/measure')[1],'barline',location='right'),'ending',number='1',type='stop'))
refuse('jump_veto',lambda r:ET.SubElement(ET.SubElement(r.findall('part/measure')[1],'direction'),'sound',dacapo='yes'))
refuse('conditional_time_only_veto',lambda r:r.findall('part/measure')[1].find('note/tie').set('time-only','1'))
refuse('different_visible_tie_number_veto',lambda r:r.findall('part/measure')[1].find('note/notations/tied').set('number','2'))
def duplicate(r):
 n=copy.deepcopy(r.findall('part/measure')[1].find('note'));n.insert(0,ET.Element('chord'));return n
refuse('ambiguous_duplicate_current_pitch_veto',lambda r:r.findall('part/measure')[1].append(duplicate(r)))

def only_one_tag_wrong(name,tag):
 r=copy.deepcopy(root);n=r.findall('part/measure')[1].find('note');parent=n if tag=='tie'else n.find('notations');cc=parent.findall(tag);i,j=[list(parent).index(c)for c in cc];children=list(parent);children[i],children[j]=children[j],children[i];parent[:]=children;source=write(name,r);q=plan(source);out=O/(name+'-output.musicxml');z=apply(q,source,out);check(name,len(z['changes'])==1 and q['proposals'][0]['reorder_existing_tags']==(['tied']if tag=='tie'else['tie']))

only_one_tag_wrong('only_visible_order_wrong','tie');only_one_tag_wrong('only_sounding_order_wrong','tied')
forged=copy.deepcopy(p);forged['proposals'][0]['following']['pitch']=['D',0,4];out=O/'forged-output.musicxml';z=apply(forged,candidate,out);check('forged_endpoint_plan_veto',not z['changes']and out.read_bytes()==before)
check('original_bytes_retained',candidate.read_bytes()==before)
(O/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'records':records},indent=2))
