import argparse,copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round59'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT/'round9')]
from source_dotted_note_reflow import plan
from source_dotted_note_export import apply,floating_events
from source_temporal_notes import read
from run_checks import schema
from lxml import etree
ap=argparse.ArgumentParser();ap.add_argument('--shard',type=int,required=True);a=ap.parse_args()
OUT=ROOT/f'round59/reflow-controls-{a.shard}-v5';OUT.mkdir(exist_ok=False)
base=json.loads((ROOT/'round59/page2-reflow-plan-v3.json').read_text());args={k:Path(v)for k,v in base['inference_inputs'].items()};candidate=Path(base['candidate']);g=cv2.imread(str(args['image']),0);q=base['proposals'][0];r=next(r for r in q['rows']if r['written_value_changed']);h=r['head'];u=q['unit'];records=[]
def record(name,passed,**kw):
    row={'name':name,'passed':bool(passed),**kw};records.append(row);(OUT/'progress.json').write_text(json.dumps(records,indent=2));print(json.dumps(row),flush=True);assert passed,name
target=OUT/'positive.musicxml';audit=apply(base,candidate,target);schema().assertValid(etree.parse(str(target)));record('actual_source_replay_schema_positive',len(audit['changes'])==1 and target.read_bytes()==(ROOT/'round59/page2-development-v2.musicxml').read_bytes())
again=OUT/'again.musicxml';audit=apply(base,target,again);record('same_plan_idempotent_bytes',not audit['changes']and again.read_bytes()==target.read_bytes())
p=plan(**args,candidate=target);record('fresh_plan_after_actual_application_no_proposals',not p['proposals'])
for name,change in [
    ('forged_dotted_value',lambda p:p['proposals'][0]['rows'][2]['value'].__setitem__('dots',0)),
    ('forged_dot_pixel_ownership',lambda p:next(r for r in p['proposals'][0]['rows']if r['written_value_changed'])['value']['dot_component']['pixels'].pop()),
    ('forged_source_stem_inventory',lambda p:p['proposals'][0]['source_stem_inventory']['objects'].pop()),
    ('forged_gap',lambda p:p['proposals'][0]['rows'][-1].__setitem__('old_gap','1/4')),
    ('forged_source_onset',lambda p:p['proposals'][0]['rows'][-1].__setitem__('onset','3')),
    ('forged_other_duration',lambda p:p['proposals'][0]['rows'][-1].__setitem__('duration','1/4')),
][a.shard::2]:
    p=copy.deepcopy(base);change(p);out=OUT/(name+'.musicxml');z=apply(p,candidate,out);record(name,not z['changes']and out.read_bytes()==candidate.read_bytes())
images=[]
if a.shard==0:
    im=g.copy();x,y,w,hh=r['value']['dot_component']['box'];im[y:y+hh,x:x+w]=255;images.append(('erase_owned_dot',im))
    im=g.copy();s=r['value']['stem'];cv2.rectangle(im,(round(s['x'])-4,round(s['free_y'])+8),(round(s['x'])+4,round(s['free_y'])+14),255,-1);images.append(('cut_owned_stem',im))
    im=g.copy();cv2.rectangle(im,(1329,465),(1334,470),0,-1);images.append(('independent_second_dot',im))
else:
    im=g.copy();x,y=h['center'];cv2.rectangle(im,(round(x)-6,round(y)-4),(round(x)+6,round(y)+4),255,-1);images.append(('erase_filled_core',im))
    im=g.copy();s=r['value']['stem'];cv2.line(im,(round(s['x'])+2,round(s['free_y'])+5),(round(s['x'])+15,round(s['free_y'])+15),0,5);images.append(('add_actual_hook',im))
    im=g.copy();cv2.line(im,(1350,450),(1350,510),0,3);cv2.ellipse(im,(1340,510),(10,7),-20,0,360,0,-1);images.append(('new_unowned_actual_stem',im))
for name,image in images:
    path=OUT/(name+'.png');cv2.imwrite(str(path),image);p=plan(**{**args,'image':path},candidate=candidate);(OUT/(name+'.json')).write_text(json.dumps(p,indent=2));out=OUT/(name+'.musicxml');z=apply(p,candidate,out);record(name,not p['proposals']and not z['changes']and out.read_bytes()==candidate.read_bytes())
if a.shard==0:
    tree=ET.parse(candidate);n=read(tree.getroot())[r['ordinal']]['node'];n.set('color','#123456');notations=n.find('notations')
    if notations is None:notations=ET.SubElement(n,'notations')
    ET.SubElement(notations,'articulations');path=OUT/'expression-input.musicxml';tree.write(path,encoding='utf-8',xml_declaration=True);p=plan(**args,candidate=path);out=OUT/'expression.musicxml';z=apply(p,path,out);record('old_expression_color_and_directions_preserved',len(z['changes'])==1 and ET.parse(out).find(".//note[@color='#123456']/notations/articulations")is not None and floating_events(ET.parse(path).getroot())==floating_events(ET.parse(out).getroot()))
else:
    tree=ET.parse(target);n=read(tree.getroot())[r['ordinal']]['node'];record('existing_tie_and_fermata_retained_without_voice_transfer',n.find("tie[@type='stop']")is not None and n.find("notations/tied[@type='stop']")is not None and n.find('notations/fermata')is not None)
    tree=ET.parse(candidate);backup=tree.find('part/measure/backup');backup.set('color','#334455');path=OUT/'backup-input.musicxml';tree.write(path,encoding='utf-8',xml_declaration=True)
    # Target the actual changed measure, rather than an unrelated movement.
    tree=ET.parse(candidate);backup=tree.findall('part/measure')[q['measure']-1].find('backup');backup.set('color','#334455');tree.write(path,encoding='utf-8',xml_declaration=True);p=plan(**args,candidate=path);out=OUT/'backup.musicxml';z=apply(p,path,out);record('protected_movement_metadata_refuses_write',not z['changes']and out.read_bytes()==path.read_bytes())
(OUT/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'records':records},indent=2))
