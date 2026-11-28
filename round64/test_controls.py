import argparse,copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'round64'),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts'),str(R/'round9')]
from source_recovered_chord_clock import plan
from source_recovered_chord_export import apply
from source_temporal_notes import read
from source_document_ties import sha
from run_checks import schema
from lxml import etree
assert Path(sys.modules['source_recovered_chord_clock'].__file__).parent==R/'round64'and Path(sys.modules['source_recovered_chord_export'].__file__).parent==R/'round64'
ap=argparse.ArgumentParser();ap.add_argument('--shard',type=int,required=True);a=ap.parse_args();O=R/f'round64/controls-{a.shard}-v4';O.mkdir(exist_ok=False);base=json.loads((R/'round64/page1-plan-v1.json').read_text());candidate=Path(base['candidate']);args={k:Path(v)for k,v in base['inference_inputs'].items()};records=[]
def record(name,ok):
 records.append({'name':name,'passed':bool(ok)});(O/'progress.json').write_text(json.dumps(records,indent=2));print(records[-1],flush=True);assert ok,name
target=O/'positive.musicxml';z=apply(base,candidate,target);schema().assertValid(etree.parse(str(target)));record('real_source_replay_schema_exact_positive',len(z['changes'])==3 and target.read_bytes()==(R/'round64/page1-development-v1.musicxml').read_bytes())
newp=next(p for p in base['proposals']if p['measure']==6);record('new_bar_preserves_all_original_pitches_and_values',newp['all_retained_pitches_exactly_preserved']and not newp['missing_ids']and all(r['new_pitch']==[r['source_note'][k]for k in ['step','alter','octave']]and r['duration']==r['source_note']['duration']for r in newp['source_rows']))
again=O/'again.musicxml';z=apply(base,target,again);record('same_plan_idempotent_bytes',not z['changes']and again.read_bytes()==target.read_bytes())
if a.shard==0:
 p=plan(**args,candidate=candidate,permit_pitch_preserving_reflow=False);out=O/'disabled.musicxml';z=apply(p,candidate,out);record('disabled_reflow_restores_exact_previous63_page',out.read_bytes()==(R/'round63/page1-development-v6.musicxml').read_bytes())
 p=plan(**args,candidate=target);record('fresh_plan_idempotent',not p['proposals'])
else:
 root=ET.parse(candidate).getroot();node=read(root)[18]['node'];notation=node.find('notations');ET.SubElement(notation,'fermata');path=O/'protected-duplicate-input.musicxml';ET.ElementTree(root).write(path,encoding='utf-8',xml_declaration=True);p=plan(**args,candidate=path);record('duplicate_with_expression_not_removed',not any(q['measure']==6 for q in p['proposals']))
for name,mutate in [
 ('forged_existing_pitch',lambda q:next(p for p in q['proposals']if p['measure']==6)['source_rows'][0]['new_pitch'].__setitem__(1,99)),
 ('forged_source_clock',lambda q:next(p for p in q['proposals']if p['measure']==6)['source_rows'][0].__setitem__('onset','999')),
 ('forged_removed_owner',lambda q:next(p for p in q['proposals']if p['measure']==6)['removed_duplicate_nodes'][0].__setitem__('retained_ordinal',999)),
 ('forged_new_pitch_key_proof',lambda q:next(r for p in q['proposals']for r in p['source_rows']if r['ordinal']is None)['pitch_proof']['source_key'].__setitem__('accepted',False)),
 ][a.shard::2]:
 q=copy.deepcopy(base);mutate(q);out=O/(name+'.musicxml');z=apply(q,candidate,out);record(name,not z['changes']and out.read_bytes()==candidate.read_bytes())
g=cv2.imread(str(args['image']),0);source_cases=[];r=next(r for r in newp['source_rows']if r['ordinal']==17);x,y=map(round,r['head']['center']);im=g.copy();cv2.rectangle(im,(x-16,y-12),(x+16,y+12),255,-1);source_cases.append(('erase_true_retained_head',6,im))
im=g.copy();cv2.line(im,(1608,490),(1608,550),0,3);cv2.ellipse(im,(1598,550),(10,7),-20,0,360,0,-1);source_cases.append(('new_unsegmented_source_note',6,im))
r=next(r for p in base['proposals']for r in p['source_rows']if r['ordinal']is None);x,y=map(round,r['head']['center']);im=g.copy();cv2.rectangle(im,(x-16,y-12),(x+16,y+12),255,-1);source_cases.append(('erase_still_key_proved_added_head',10,im))
for name,measure,image in source_cases[a.shard::2]:
 path=O/(name+'.png');cv2.imwrite(str(path),image);p=plan(**{**args,'image':path},candidate=candidate);(O/(name+'.json')).write_text(json.dumps(p,indent=2));record(name,not any(q['measure']==measure for q in p['proposals']))
(O/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'records':records},indent=2))
