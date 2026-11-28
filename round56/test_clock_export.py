import argparse,copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round56'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT/'round9')]
from source_body_clock import plan
from source_body_clock_export import apply
from source_temporal_notes import read
from run_checks import schema
from lxml import etree
ap=argparse.ArgumentParser();ap.add_argument('--shard',type=int,required=True);ap.add_argument('--version',default='v2');a=ap.parse_args();OUT=ROOT/f'round56/export-controls-{a.shard}-{a.version}';OUT.mkdir(exist_ok=False);base=json.loads((ROOT/'round56/page1-clock-plan-v5.json').read_text());candidate=Path(base['candidate']);records=[]
def record(name,passed):records.append({'name':name,'passed':bool(passed)});(OUT/'progress.json').write_text(json.dumps(records,indent=2));print(json.dumps(records[-1]),flush=True);assert passed,name
target=OUT/'positive.musicxml';r=apply(base,candidate,target);schema().assertValid(etree.parse(str(target)));record('positive_two_complete_source_bars_schema_content',len(r['changes'])==2)
out=OUT/'again.musicxml';r=apply(base,target,out);record('same_plan_idempotent_bytes',not r['changes']and out.read_bytes()==target.read_bytes())
p6=lambda p:next(q for q in p['proposals']if q['measure']==6)
new=lambda p:next(r for r in p['source_rows']if r['ordinal']is None)
for i,(name,fn)in enumerate([('missing_head',lambda p:p['source_rows'].pop()),('wrong_missing_onset',lambda p:new(p).__setitem__('onset','1/4')),('wrong_source_pitch',lambda p:new(p).__setitem__('new_pitch',['G',0,2])),('wrong_voice',lambda p:p['source_streams'][0].__setitem__('voice','999')),('unaccepted_head_kind',lambda p:p['source_rows'][0]['shape_proof'].__setitem__('iou',0)),('unaccepted_flag',lambda p:next(r for r in p['source_rows']if r['value'].get('flag'))['value']['flag'].__setitem__('accepted',False)),('unproved_sign_absence',lambda p:new(p)['pitch_proof']['all_supported_source_signs_excluded'].__setitem__('accepted',False)),('forged_complete_length',lambda p:p['source_complete_length_proof'].__setitem__('tested_lengths',[])),('removed_source_beam',lambda p:p['source_rails'].pop()),('missing_actual_rest',lambda p:next(s for s in p['source_streams']if any(a['rest']for a in s['attacks']))['attacks'].pop(0)),('forged_residual_identity',lambda p:p.__setitem__('residual_binding_model_ordinals',[])),('forged_staff_transfer',lambda p:next(r for r in p['source_rows']if r['source_note']and r['staff']!=r['source_note']['staff']).__setitem__('staff','2'))]):
    if i%2!=a.shard:continue
    q=copy.deepcopy(base);fn(p6(q));out=OUT/(name+'.musicxml');r=apply(q,candidate,out);record(name,not r['changes']and out.read_bytes()==candidate.read_bytes())
if a.shard==0:
    q=copy.deepcopy(base);q['source_inputs'][0]['sha256']='0'*64
    try:apply(q,candidate,OUT/'stale.musicxml')
    except AssertionError:record('changed_source_hash_refused',True)
    else:record('changed_source_hash_refused',False)
args={k:Path(v)for k,v in base['inference_inputs'].items()}
if a.shard==0:
    tree=ET.parse(candidate);nn=read(tree.getroot());node=next(n['node']for n in nn if n['measure']==6 and n['staff']=='2'and n['step']=='F'and n['octave']==4);node.set('color','#123456');notation=node.find('notations');ET.SubElement(ET.SubElement(notation,'articulations'),'accent');m=tree.findall('part/measure')[5];d=ET.Element('direction',placement='above');ET.SubElement(ET.SubElement(d,'direction-type'),'words').text='retain expression';ET.SubElement(d,'staff').text='2';m.insert(0,d);path=OUT/'protected-input.musicxml';tree.write(path,encoding='utf-8',xml_declaration=True);q=plan(**args,candidate=path);out=OUT/'protected.musicxml';r=apply(q,path,out);schema().assertValid(etree.parse(str(out)));record('protected_expression_and_direction_survive_staff_transfer',len(r['changes'])==2 and ET.parse(out).find(".//note[@color='#123456']/notations/articulations/accent")is not None)
else:
    tree=ET.parse(candidate);n=next(n['node']for n in read(tree.getroot())if n['measure']==6 and n['staff']=='2'and n['step']=='F'and n['octave']==4);ET.SubElement(n,'tie',type='start');path=OUT/'tied-transfer-input.musicxml';tree.write(path,encoding='utf-8',xml_declaration=True);q=plan(**args,candidate=path);record('existing_sounding_tie_prevents_unproved_staff_transfer',not any(p['measure']==6 for p in q['proposals']))
    tree=ET.parse(candidate);n=next(n['node']for n in read(tree.getroot())if n['measure']==6 and n['staff']=='1'and n['step']=='A'and n['octave']==3);ET.SubElement(n,'tie',type='start');path=OUT/'tied-pitch-input.musicxml';tree.write(path,encoding='utf-8',xml_declaration=True);q=plan(**args,candidate=path);record('existing_sounding_tie_prevents_pitch_rebinding',not any(p['measure']==6 for p in q['proposals']))
(OUT/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'total':len(records),'records':records},indent=2))
