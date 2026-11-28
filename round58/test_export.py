import argparse,copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round58'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT/'round9')]
from source_multirole_clock import plan
from source_multirole_export import apply,semantic,floating_events
from source_temporal_notes import read
from run_checks import schema
from lxml import etree
ap=argparse.ArgumentParser();ap.add_argument('--shard',type=int,required=True);ap.add_argument('--version',default='v3');a=ap.parse_args();OUT=ROOT/f'round58/export-controls-{a.shard}-{a.version}';OUT.mkdir(exist_ok=False);base=json.loads((ROOT/'round58/page1-role-plan-v18.json').read_text());candidate=Path(base['candidate']);records=[];select=lambda p:next(q for q in p['proposals']if any(r['addition_kind']=='same_actual_body_other_stem'for r in q['source_rows']if r['ordinal']is None));missing=lambda q:next(r for r in q['source_rows']if r['ordinal']is None)
def record(name,passed):
    records.append({'name':name,'passed':bool(passed)});(OUT/'progress.json').write_text(json.dumps(records,indent=2));print(json.dumps(records[-1]),flush=True);assert passed,name
target=OUT/'positive.musicxml';r=apply(base,candidate,target);schema().assertValid(etree.parse(str(target)));record('source_two_bars_schema_all_old_nodes_plus_three',len(r['changes'])==2 and r['added_pitched_notes']==3)
out=OUT/'again.musicxml';r=apply(base,target,out);record('same_plan_idempotent_bytes',not r['changes']and out.read_bytes()==target.read_bytes())
mutations=[('forged_missing_body_peer',lambda q:missing(q).__setitem__('owned_peer','absent')),('forged_source_clock',lambda q:missing(q).__setitem__('onset','1/4')),('forged_source_pitch',lambda q:missing(q).__setitem__('new_pitch',['G',0,5])),('forged_independent_length',lambda q:q['source_principal_clock_proof'].__setitem__('source_bar_length','5')),('forged_partial_tail',lambda q:next(s for s in q['source_streams']if s['empty_tail']!='0').__setitem__('empty_tail','0')),('forged_role_stem',lambda q:missing(q)['value']['stem'].__setitem__('direction','up')),('forged_numeral_exclusion',lambda q:q['source_full_beam_groups'][0]['supported_digit_exclusion'].__setitem__('excluded',False)),('forged_mixed_body',lambda q:q['source_mixed_body_proofs'][0]['proof']['bodies'].pop()),('forged_source_rail',lambda q:q['source_rails'].pop()),('forged_source_flag',lambda q:next(r for r in q['source_rows']if r['value'].get('flag'))['value']['flag'].__setitem__('accepted',False))]
for name,fn in mutations[a.shard::2]:
    p=copy.deepcopy(base);fn(select(p));out=OUT/(name+'.musicxml');r=apply(p,candidate,out);record(name,not r['changes']and out.read_bytes()==candidate.read_bytes())
args={k:Path(v)for k,v in base['inference_inputs'].items()};mi=select(base)['measure']
if a.shard==0:
    tree=ET.parse(candidate);m=tree.findall('part/measure')[mi-1];n=next(n['node']for n in read(tree.getroot())if n['measure']==mi and n['step']=='E'and n['octave']==5);n.set('color','#345678');notation=n.find('notations');ET.SubElement(notation,'fermata');path=OUT/'protected-input.musicxml';tree.write(path,encoding='utf-8',xml_declaration=True);p=plan(**args,candidate=path);out=OUT/'protected.musicxml';r=apply(p,path,out);record('existing_note_expression_retained',len(r['changes'])==2 and ET.parse(out).find(".//note[@color='#345678']/notations/fermata")is not None and floating_events(ET.parse(path).getroot())==floating_events(ET.parse(out).getroot()))
else:
    tree=ET.parse(candidate);n=next(n['node']for n in read(tree.getroot())if n['measure']==mi and n['step']=='F'and n['octave']==4);ET.SubElement(n,'tie',type='start');path=OUT/'tied-transfer-input.musicxml';tree.write(path,encoding='utf-8',xml_declaration=True);p=plan(**args,candidate=path);record('current_sounding_tie_on_voice_transfer_refuses_bar',not any(q['measure']==mi for q in p['proposals']))
(OUT/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'records':records},indent=2))
