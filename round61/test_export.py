import argparse,copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'round61'),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts'),str(R/'round9')]
from source_joint_staff_clock import plan
from source_joint_staff_export import apply
from source_temporal_notes import read
from source_document_ties import sha
from run_checks import schema
from lxml import etree
ap=argparse.ArgumentParser();ap.add_argument('--shard',type=int,required=True);a=ap.parse_args();O=R/f'round61/export-controls-{a.shard}-v2';O.mkdir(exist_ok=False)
base=json.loads((R/'round61/page1-joint-plan-v2.json').read_text());candidate=Path(base['candidate']);args={k:Path(v)for k,v in base['inference_inputs'].items()};records=[]
def record(name,ok):
 records.append({'name':name,'passed':bool(ok)});(O/'progress.json').write_text(json.dumps(records,indent=2));print(records[-1],flush=True);assert ok,name
out=O/'positive.musicxml';z=apply(base,candidate,out);schema().assertValid(etree.parse(str(out)));record('real_source_replay_schema_and_exact_output',len(z['changes'])==1 and out.read_bytes()==(R/'round61/page1-development-v1.musicxml').read_bytes())
before=sha(candidate);nn=read(ET.parse(out).getroot());old=read(ET.parse(candidate).getroot());record('all_original_pitched_notes_retained',len(nn)==len(old)and sha(candidate)==before)
bar=ET.parse(out).findall('part/measure')[8];notes=bar.findall('note');gr=next(n for n in notes if n.find('grace')is not None);j=notes.index(gr);record('zero_duration_grace_precedes_same_pitch_principal',j+1<len(notes)and notes[j+1].findtext('pitch/step')=='C'and notes[j+1].findtext('pitch/octave')=='5'and notes[j+1].findtext('voice')==gr.findtext('voice')and gr.find('duration')is None)
check=next(n for n in nn if n['measure']==9 and n['staff']=='1'and not n['grace']and n['step']=='C'and n['octave']==5);record('real_half_keeps_two_quarters_no_ratio',check['duration']=='2'and check['node'].findtext('type')=='half'and check['node'].find('time-modification')is None)
again=O/'again.musicxml';z=apply(base,out,again);record('same_plan_idempotent_bytes',not z['changes']and again.read_bytes()==out.read_bytes())
for name,change in [
 ('forged_clock',lambda p:p['proposals'][0]['source_rows'][0].__setitem__('onset','999')),
 ('forged_projection',lambda p:p['proposals'][0]['joint_source_clock_proof'].__setitem__('distinct_clock_projections',0)),
 ('forged_voice_label_minimum',lambda p:p['proposals'][0]['voice_labels_only_assignment_proof'].__setitem__('minimum_transfer_count',999)),
 ('forged_rest_target',lambda p:p['proposals'][0]['source_rest_targets'][0].__setitem__('onset','0')),
 ('forged_grace_anchor',lambda p:p['proposals'][0]['source_graces'][0].__setitem__('anchor_ordinal',114)),
 ('forged_grace_source_proof',lambda p:p['proposals'][0]['source_graces'][0]['source_grace_proof'].__setitem__('written_type','16th')),
 ][a.shard::2]:
 p=copy.deepcopy(base);change(p);target=O/(name+'.musicxml');z=apply(p,candidate,target);record(name,not z['changes']and target.read_bytes()==candidate.read_bytes())
if a.shard==0:
 fresh=plan(**args,candidate=out);record('fresh_replan_no_additional_changes',not fresh['proposals'])
 root=ET.parse(candidate).getroot();m=root.findall('part/measure')[8];move=next(n for n in m if n.tag=='backup');move.set('color','#234567');src=O/'protected-movement-input.musicxml';ET.ElementTree(root).write(src,encoding='utf-8',xml_declaration=True);p=plan(**args,candidate=src);target=O/'protected-movement.musicxml';z=apply(p,src,target);record('protected_movement_refused',p['proposals']and not z['changes']and target.read_bytes()==src.read_bytes())
else:
 root=ET.parse(candidate).getroot();gr=read(root)[120]['node'];notations=gr.find('notations')
 if notations is None:notations=ET.SubElement(gr,'notations')
 ET.SubElement(notations,'fermata');gr.find('grace').set('steal-time-previous','10');src=O/'grace-expression-input.musicxml';ET.ElementTree(root).write(src,encoding='utf-8',xml_declaration=True);p=plan(**args,candidate=src);target=O/'grace-expression.musicxml';z=apply(p,src,target);schema().assertValid(etree.parse(str(target)));gr=next(n['node']for n in read(ET.parse(target).getroot())if n['measure']==9 and n['grace']);record('grace_original_attributes_and_expression_retained',len(z['changes'])==1 and gr.find('notations/fermata')is not None and gr.find('grace').get('steal-time-previous')=='10')
(O/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'records':records},indent=2))
