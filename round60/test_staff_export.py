import argparse,copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round60'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT/'round9')]
from source_ordinary_staff_clock import plan
from source_ordinary_staff_export import apply
from source_temporal_notes import read
from run_checks import schema
from lxml import etree
ap=argparse.ArgumentParser();ap.add_argument('--shard',type=int,required=True);a=ap.parse_args();OUT=ROOT/f'round60/export-controls-{a.shard}-v2';OUT.mkdir(exist_ok=False);base=json.loads((ROOT/'round60/page1-staff-plan-v6.json').read_text());candidate=Path(base['candidate']);args={k:Path(v)for k,v in base['inference_inputs'].items()};records=[]
def record(name,passed):
 records.append({'name':name,'passed':bool(passed)});(OUT/'progress.json').write_text(json.dumps(records,indent=2));print(json.dumps(records[-1]),flush=True);assert passed,name
out=OUT/'positive.musicxml';z=apply(base,candidate,out);schema().assertValid(etree.parse(str(out)));record('real_source_replay_schema_positive',len(z['changes'])==1 and out.read_bytes()==(ROOT/'round60/page1-development-v1.musicxml').read_bytes())
again=OUT/'again.musicxml';z=apply(base,out,again);record('same_plan_idempotent_bytes',not z['changes']and again.read_bytes()==out.read_bytes())
changes=[('forged_duplicate_owner',lambda p:p['proposals'][0]['duplicate_model_nodes'][0].__setitem__('retained_ordinal',999)),('forged_false_grace_natural',lambda p:next(r for r in p['proposals'][0]['source_rows']if r['source_note']['grace'])['ordinary_from_false_grace_proof'].__setitem__('prior_source_role','absent')),('forged_source_clock',lambda p:p['proposals'][0]['source_rows'][0].__setitem__('onset','0')),('forged_ruler_proof',lambda p:p['proposals'][0]['source_rows'][0]['shape_proof']['actual_line_proofs'].__setitem__('each_line_predicted_without_its_own_ink',False)),('forged_curve_exclusion',lambda p:p['proposals'][0]['source_full_beam_groups'][0]['supported_digit_exclusion'].__setitem__('excluded',False)),('forged_actual_rail',lambda p:p['proposals'][0]['source_rails'].pop())]
for name,change in changes[a.shard::2]:
 p=copy.deepcopy(base);change(p);target=OUT/(name+'.musicxml');z=apply(p,candidate,target);record(name,not z['changes']and target.read_bytes()==candidate.read_bytes())
if a.shard==0:
 p=plan(**args,candidate=out);record('fresh_plan_no_new_staff_changes',not p['proposals'])
 tree=ET.parse(candidate);n=read(tree.getroot())[base['proposals'][0]['duplicate_model_nodes'][0]['removed_ordinal']]['node'];n.set('color','#234567');path=OUT/'protected-duplicate-input.musicxml';tree.write(path,encoding='utf-8',xml_declaration=True);p=plan(**args,candidate=path);target=OUT/'protected-duplicate.musicxml';z=apply(p,path,target);record('duplicate_with_protected_content_refuses_removal',not z['changes']and target.read_bytes()==path.read_bytes())
else:
 tree=ET.parse(candidate);r=next(r for r in base['proposals'][0]['source_rows']if r['source_note']['grace']);n=read(tree.getroot())[r['ordinal']]['node'];notations=n.find('notations')
 if notations is None:notations=ET.SubElement(n,'notations')
 ET.SubElement(notations,'fermata');path=OUT/'false-grace-expression-input.musicxml';tree.write(path,encoding='utf-8',xml_declaration=True);p=plan(**args,candidate=path);target=OUT/'retained-expression.musicxml';z=apply(p,path,target);matches=[n for n in read(ET.parse(target).getroot())if n['measure']==base['proposals'][0]['measure']and n['staff']==r['staff']and n['voice']==r['voice']and n['onset']==r['onset']and(n['step'],n['octave'])==(r['step'],r['octave'])];record('false_grace_retains_original_expression',len(z['changes'])==1 and len(matches)==1 and not matches[0]['grace']and matches[0]['node'].find('notations/fermata')is not None)
(OUT/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'records':records},indent=2))
