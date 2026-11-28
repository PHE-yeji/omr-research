import argparse,copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round57'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT/'round9')]
from source_grace_chord_clock import plan
from source_grace_chord_export import apply,semantic
from source_temporal_notes import read
from run_checks import schema
from lxml import etree
ap=argparse.ArgumentParser();ap.add_argument('--shard',type=int,required=True);ap.add_argument('--version',default='v2');a=ap.parse_args();OUT=ROOT/f'round57/export-controls-{a.shard}-{a.version}';OUT.mkdir(exist_ok=False);base=json.loads((ROOT/'round57/page1-body-plan-v5.json').read_text());candidate=Path(base['candidate']);records=[];q18=lambda p:next(q for q in p['proposals']if q['preserved_graces']);missing=lambda q:next(r for r in q['source_rows']if r['ordinal']is None);grace=lambda q:q['preserved_graces'][0]
def record(name,passed):
    records.append({'name':name,'passed':bool(passed)});(OUT/'progress.json').write_text(json.dumps(records,indent=2));print(json.dumps(records[-1]),flush=True);assert passed,name
target=OUT/'positive.musicxml';r=apply(base,candidate,target);schema().assertValid(etree.parse(str(target)));record('positive_three_bars_and_source_chord_added',len(r['changes'])==3 and r['added_pitched_notes']==3)
before=ET.parse(candidate);after=ET.parse(target);record('grace_node_retained_exactly',semantic(before.find('.//note[grace]'))==semantic(after.find('.//note[grace]')))
out=OUT/'again.musicxml';r=apply(base,target,out);record('same_plan_idempotent_bytes',not r['changes']and out.read_bytes()==target.read_bytes())
mutations=[('curve_absence_forged',lambda q:q['source_nonhead_exclusions'][0]['proof']['supported_head_exclusion'].__setitem__('accepted',False)),('curve_end_taper_forged',lambda q:q['source_nonhead_exclusions'][0]['proof']['actual_curve'].__setitem__('both_actual_ends_taper_to_half_middle_or_less',False)),('grace_evidence_forged',lambda q:grace(q)['source_grace_proof'].__setitem__('accepted',False)),('grace_clock_forged',lambda q:grace(q)['source_note'].__setitem__('duration','1/2')),('anchor_clock_forged',lambda q:grace(q).__setitem__('anchor_id','not-an-anchor')),('missing_chord_pitch_forged',lambda q:missing(q).__setitem__('new_pitch',['B',-1,3])),('chord_peer_forged',lambda q:missing(q).__setitem__('owned_chord_peer','absent')),('source_sign_exclusion_forged',lambda q:missing(q)['pitch_proof']['all_supported_source_signs_excluded'].__setitem__('accepted',False)),('source_grace_flag_forged',lambda q:grace(q)['source_grace_proof']['source_flag']['proof'].__setitem__('level',2)),('source_chord_onset_forged',lambda q:missing(q).__setitem__('onset','0')),('source_chord_stem_forged',lambda q:missing(q)['value']['stem'].__setitem__('x',0)),('source_rail_forged',lambda q:q['source_rails'].pop())]
for name,mutate in mutations[a.shard::2]:
    p=copy.deepcopy(base);mutate(q18(p));out=OUT/(name+'.musicxml');r=apply(p,candidate,out);record(name,not r['changes']and out.read_bytes()==candidate.read_bytes())
args={k:Path(v)for k,v in base['inference_inputs'].items()};mi=q18(base)['measure'];gridx=grace(q18(base))['ordinal']
if a.shard==0:
    tree=ET.parse(candidate);n=read(tree.getroot())[gridx]['node'];n.set('color','#345678');n.find('grace').set('slash','yes');n.find('notations').append(ET.Element('fermata'));path=OUT/'grace-expression-input.musicxml';tree.write(path,encoding='utf-8',xml_declaration=True);p=plan(**args,candidate=path);out=OUT/'grace-expression.musicxml';r=apply(p,path,out);record('existing_grace_expression_and_attributes_retained',any(q['measure']==mi for q in r['changes'])and semantic(ET.parse(out).find(".//note[@color='#345678']"))==semantic(n))
else:
    tree=ET.parse(candidate);node=read(tree.getroot())[gridx]['node'];ET.SubElement(node,'tie',type='start');path=OUT/'tied-grace-input.musicxml';tree.write(path,encoding='utf-8',xml_declaration=True);p=plan(**args,candidate=path);record('sounding_tie_on_grace_refuses_target',not any(q['measure']==mi for q in p['proposals']))
(OUT/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'records':records},indent=2))
