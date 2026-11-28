"""Verify only completed prototype evidence; report regression progress exactly."""
import collections,copy,hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round31'));from export_roles import apply,read_notes,pitch
OUT=ROOT/'round31';load=lambda p:json.loads((ROOT/p).read_text());ev=load('round31/xml-evaluation.json');assert ev['strict_matches']==ev['independent_matches']==201 and ev['observed']==202 and ev['complete_bars']==9 and ev['other7_measures_events_unchanged']
controls=[load(f'round31/controls-final-{i}/results.json')for i in [0,1]];assert all(r['completed']==r['total']==r['passed']==6 and r['all_passed']for r in controls)
p=load('round31/physical-plan.json');candidate=OUT/'op55-development.musicxml';p['source_candidate_sha256']=hashlib.sha256(candidate.read_bytes()).hexdigest();run=ROOT/'round29/unseen-op55no2/first-inference/baseline/page-05';again=OUT/'idempotent.musicxml';idempotent=apply(p,candidate,run/'source.png',run/'tokens.json',again);assert again.read_bytes()==candidate.read_bytes()and idempotent['already_correct_measures']==[2,3,4]
before=ET.parse(ROOT/'round30/entrypoints/op55-on/page-05/source.candidate.musicxml').getroot();after=ET.parse(candidate).getroot()
def normalized(e):
    e=copy.deepcopy(e)
    for c in e.iter():c.tail=None;c.text=c.text.strip()if c.text and c.text.strip()else None
    return ET.tostring(e).decode()
def expressions(m):
    values=[]
    for n in m.findall('note'):
        for c in n:
            if c.tag=='notations':values.extend(normalized(e)for e in c if e.tag!='tuplet')
            elif c.tag not in ['chord','grace','pitch','duration','voice','type','dot','time-modification','stem','staff','beam']:values.append(normalized(c))
    return collections.Counter(values)
expression_rows=[];export_audit=load('round31/export-audit.json');source_plan=load('round31/physical-plan.json');after_notes=read_notes(after)
for mi in [2,3,4]:
    a=expressions(before.findall('part/measure')[mi-1]);b=expressions(after.findall('part/measure')[mi-1]);allowed=collections.Counter();audit=next(r for r in export_audit['changes']if r['measure']==mi);pr=next(r for r in source_plan['proposals']if r['measure']==mi)
    for transfer in audit['merged_duplicate_source_roles']:
        row=next(r for r in pr['source_notes']if r['head_id']==transfer['source_head']);target=[n for n in after_notes if n['part']==1 and n['measure']==mi and n['staff']==row['staff']and n['onset']==row['onset']and pitch(n)==pitch(row)];assert len(target)==1
        for e in target[0]['node'].findall('notations/slur'):
            key=normalized(e)
            if e.get('type')=='stop'and a[key]>=2 and b[key]>=1:allowed[key]+=min(transfer['slur_stops_moved_to_actual_source_attack'],(a-b)[key])
    assert not(b-a)and a-b==allowed,(mi,a-b,b-a,allowed);expression_rows.append({'measure':mi,'original_non_tuplet_expressions_preserved_modulo_proved_identical_duplicate_stops':True,'before_count':sum(a.values()),'after_count':sum(b.values()),'identical_duplicate_stops_coalesced':sum(allowed.values())})
for r in load('round30/production-frozen.json'):assert hashlib.sha256(Path(r['path']).read_bytes()).hexdigest()==r['sha256'],r['path']
for r in load('round31/prototype-frozen.json'):assert hashlib.sha256(Path(r['path']).read_bytes()).hexdigest()==r['sha256'],r['path']
for old,sha in [('round29/unseen-op55no2/first-inference/page-05/source.candidate.musicxml','49ab3ab06653db029d7c12999d19e6b27cd55d45d64d8063fec34956f0fd5044'),('round28/unseen-op62/first-inference/page-06/source.candidate.musicxml','6f043c444a3d4c77a4c1b7f7ee79e623883e9549ad9b116be9c2829475804b03')]:assert hashlib.sha256((ROOT/old).read_bytes()).hexdigest()==sha
reg=[load(f'round31/regression-{i}/results.json')for i in [0,1]];regrows=[r for shard in reg for r in shard['rows']];diag=load('round31/publisher-octave-diagnosis/results.json');assert all(r['patched_written_audit']==[202,202]for r in diag['results'].values())
result={'round':31,'experimental_prototype_not_production_integration':True,'production_round30_all75files_unchanged':True,'strict':[201,202],'independent_actual':[201,202],'complete_bars':[9,10],'observed_notes':202,'source59_60_61_strict_and_native':[[34,34],[35,35],[32,32]],'other7_measure_events_unchanged':True,'current_counter_controls':[12,12],'byte_idempotence':True,'expression_preservation':expression_rows,'first_frozen_op55_still':[102,202],'first_frozen_op62_still':[143,155],'post_reference_development_not_unseen':True,'renderer_diagnosis':diag,'regression_progress':{'completed':sum(r['completed']for r in reg),'total':33,'errors':[r for r in regrows if r.get('error')],'changed':[r for r in regrows if r.get('changed_measures')],'all_finished':all(r['completed']==r['total']for r in reg)},'candidate':str(candidate),'candidate_sha256':hashlib.sha256(candidate.read_bytes()).hexdigest(),'general_goal_complete':False,'remaining':'finish33-page regression and integrate/test full entrypoints; retain printed E3 versus reference E4 discrepancy; source meter and full expression/layout; further truly unseen work'}
(OUT/'checkpoint-verification.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k not in ['renderer_diagnosis','expression_preservation']},indent=2))
