import argparse,copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'round63'),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts'),str(R/'round9')]
from source_recovered_chord_clock import plan
from source_recovered_chord_export import apply
from source_temporal_notes import read
from source_document_ties import sha
from run_checks import schema
from lxml import etree
ap=argparse.ArgumentParser();ap.add_argument('--shard',type=int,required=True);a=ap.parse_args();O=R/f'round63/export-controls-{a.shard}-v1';O.mkdir(exist_ok=False);base=json.loads((R/'round63/page1-plan-v6.json').read_text());candidate=Path(base['candidate']);args={k:Path(v)for k,v in base['inference_inputs'].items()};records=[]
def record(name,ok):
 records.append({'name':name,'passed':bool(ok)});(O/'progress.json').write_text(json.dumps(records,indent=2));print(records[-1],flush=True);assert ok,name
out=O/'positive.musicxml';z=apply(base,candidate,out);schema().assertValid(etree.parse(str(out)));record('real_source_replay_schema_exact_positive',len(z['changes'])==2 and out.read_bytes()==(R/'round63/page1-development-v6.musicxml').read_bytes());record('one_missing_chord_member_and_one_empty_duplicate',z['added_pitched_notes']==1 and z['removed_proved_duplicate_ordinals']==[62])
again=O/'again.musicxml';z=apply(base,out,again);record('same_plan_idempotent_bytes',not z['changes']and again.read_bytes()==out.read_bytes())
for name,change in [
 ('forged_added_pitch',lambda q:next(r for r in q['proposals'][0]['source_rows']if r['ordinal']is None)['new_pitch'].__setitem__(1,0)),
 ('forged_partial_clock',lambda q:q['proposals'][1]['source_rows'][0].__setitem__('onset','999')),
 ('forged_removed_duplicate_owner',lambda q:q['proposals'][1]['removed_duplicate_nodes'][0].__setitem__('retained_ordinal',61)),
 ('forged_shared_stem',lambda q:next(r for r in q['proposals'][0]['source_rows']if r['ordinal']is None)['value']['stem'].__setitem__('x',0)),
 ('forged_sign_exclusion',lambda q:next(r for r in q['proposals'][0]['source_rows']if r['ordinal']is None)['pitch_proof']['all_supported_source_signs_excluded'].__setitem__('accepted',False)),
 ('forged_source_clock_projection',lambda q:q['proposals'][0]['source_clock_proof'].__setitem__('distinct_clock_projections',99)),
 ][a.shard::2]:
 q=copy.deepcopy(base);change(q);target=O/(name+'.musicxml');z=apply(q,candidate,target);record(name,not z['changes']and target.read_bytes()==candidate.read_bytes())
if a.shard==0:
 fresh=plan(**args,candidate=out);record('fresh_replan_has_no_additional_changes',not fresh['proposals'])
 root=ET.parse(candidate).getroot();node=read(root)[62]['node'];notation=node.find('notations');ET.SubElement(notation,'fermata');path=O/'protected-duplicate-input.musicxml';ET.ElementTree(root).write(path,encoding='utf-8',xml_declaration=True);p=plan(**args,candidate=path);target=O/'protected-duplicate.musicxml';z=apply(p,path,target);record('protected_duplicate_not_removed',not any(r['measure']==14 for r in z['changes']))
else:
 root=ET.parse(candidate).getroot();r=next(r for r in base['proposals'][1]['source_rows']if r['ordinal']==61);node=read(root)[61]['node'];notation=node.find('notations');ET.SubElement(notation,'fermata');path=O/'retained-expression-input.musicxml';ET.ElementTree(root).write(path,encoding='utf-8',xml_declaration=True);p=plan(**args,candidate=path);target=O/'retained-expression.musicxml';z=apply(p,path,target);record('retimed_note_keeps_original_expression',any(r['measure']==14 for r in z['changes'])and any(n['node'].find('notations/fermata')is not None for n in read(ET.parse(target).getroot())if n['measure']==14))
(O/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'records':records},indent=2))
