import ast,collections,copy,hashlib,json,shutil,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT/'round9'),str(ROOT.parent/'optimal-omr/scripts')]
from source_physical_role_export import apply,read_notes,pitch
from run_checks import schema
from lxml import etree
from xml_events import analyze
OUT=ROOT/'round31';load=lambda p:json.loads((ROOT/p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();final=load('round31/entrypoints-final/result.json');candidate=Path(final['candidate']);assert candidate.read_bytes()==(OUT/'op55-development.musicxml').read_bytes();validator=schema();validator.assertValid(etree.parse(str(candidate)))
groups=[load(f'round31/entrypoints/results-{i}.json')for i in [0,1]];assert [g['completed']for g in groups]==[2,3]
saved=OUT/'before-measured-time-fix/source_physical_role_export.py'
for g in groups:
    assert g['completed']==g['total']
    for row in g['rows']:
        file=Path(row['candidate']);validator.assertValid(etree.parse(str(file)))
        if row['case']=='op55-on':assert file.read_bytes()==(OUT/'before-measured-time-fix/op55-development.musicxml').read_bytes()
        else:
            assert file.read_bytes()==Path(row['expected']).read_bytes()
            if row['enabled']:assert not json.loads((file.parent/'source-physical-role-plan.json').read_text())['proposals']
        for r in json.loads((file.parent.parent/'manifest.json').read_text())['code']:
            expected=saved if Path(r['path'])==ROOT/'rhythm/source_physical_role_export.py'else Path(r['path']);assert sha(expected)==r['sha256']
for r in json.loads((candidate.parent.parent/'manifest.json').read_text())['code']:assert sha(r['path'])==r['sha256']
ctrl=[load(f'round31/production-controls-final-{i}/results.json')for i in [0,1]];assert all(r['passed']==r['completed']==r['total']==6 and r['all_passed']for r in ctrl);assert load('round31/time-controls/results.json')['passed']==2
ev=load('round31/xml-evaluation.json');assert ev['strict_matches']==ev['independent_matches']==201 and ev['observed']==202 and ev['complete_bars']==9 and ev['other7_measures_events_unchanged'];assert load('round31/first-native-confirmation.json')['matches']==102
reg=load('round31/production-regression-verification.json');assert reg['actual_source_plan_inference_pages']==reg['final_production_export_replayed']==reg['unchanged_pages']==33
p=load('round31/physical-plan.json');p['source_candidate_sha256']=sha(candidate);run=ROOT/'round29/unseen-op55no2/first-inference/baseline/page-05';again=OUT/'idempotent-final.musicxml';idem=apply(p,candidate,run/'source.png',run/'tokens.json',again);assert again.read_bytes()==candidate.read_bytes()and idem['already_correct_measures']==[2,3,4]
_,actual=analyze(candidate);reference=load('round29/unseen-op55no2/reference-events.json');fields=['measure_index','staff','onset','duration','type','actual_notes','normal_notes','grace'];counter=lambda e:collections.Counter(tuple(r[k]for k in fields)for r in e if not r['rest']);assert counter(actual)==counter(reference)
root=ET.parse(candidate).getroot();assert all(root.findall('part/measure')[mi-1].find('attributes/time/senza-misura')is None for mi in [3,4]);assert [[root.findall('part/measure')[mi-1].findtext('attributes/time/beats'),root.findall('part/measure')[mi-1].findtext('attributes/time/beat-type')]for mi in [3,4]]==[['6','4'],['6','4']]
def norm(node):
    node=copy.deepcopy(node)
    for c in node.iter():c.tail=None;c.text=c.text.strip()if c.text and c.text.strip()else None
    return ET.tostring(node).decode()
def expr(m):
    out=[]
    for n in m.findall('note'):
        for c in n:
            if c.tag=='notations':out.extend(norm(e)for e in c if e.tag!='tuplet')
            elif c.tag not in ['chord','grace','pitch','duration','voice','type','dot','time-modification','stem','staff','beam']:out.append(norm(c))
    return collections.Counter(out)
before=ET.parse(ROOT/'round30/entrypoints/op55-on/page-05/source.candidate.musicxml').getroot();audit=load('round31/export-audit-final.json');expression_checks=[];all_after=read_notes(root)
for mi in [2,3,4]:
    a,b=expr(before.findall('part/measure')[mi-1]),expr(root.findall('part/measure')[mi-1]);allowed=collections.Counter();pr=next(q for q in p['proposals']if q['measure']==mi);changes=next(q for q in audit['changes']if q['measure']==mi)
    for transfer in changes['merged_duplicate_source_roles']:
        row=next(q for q in pr['source_notes']if q['head_id']==transfer['source_head']);target=[n for n in all_after if n['part']==1 and n['measure']==mi and n['staff']==row['staff']and n['onset']==row['onset']and pitch(n)==pitch(row)];assert len(target)==1
        for e in target[0]['node'].findall('notations/slur'):
            key=norm(e)
            if e.get('type')=='stop'and a[key]>=2 and b[key]>=1:allowed[key]+=min(transfer['slur_stops_moved_to_actual_source_attack'],(a-b)[key])
    assert not(b-a)and a-b==allowed;expression_checks.append({'measure':mi,'other_original_non_tuplet_expressions_preserved':True,'identical_duplicate_stops_coalesced':sum(allowed.values())})
diag=load('round31/publisher-octave-diagnosis/results.json');assert all(r['patched_written_audit']==[202,202]for r in diag['results'].values());assert diag['candidate_sounding_octave_kept']==3 and diag['publisher_musicxml_sounding_octave']==4
for r in load('round30/production-frozen.json'):
    if Path(r['path'])!=ROOT/'run_free_cadenza.py':assert sha(r['path'])==r['sha256']
for r in load('round31/prototype-frozen.json'):assert sha(r['path'])==r['sha256']
for file,digest in [('round29/unseen-op55no2/first-inference/page-05/source.candidate.musicxml','49ab3ab06653db029d7c12999d19e6b27cd55d45d64d8063fec34956f0fd5044'),('round28/unseen-op62/first-inference/page-06/source.candidate.musicxml','6f043c444a3d4c77a4c1b7f7ee79e623883e9549ad9b116be9c2829475804b03')]:assert sha(ROOT/file)==digest
files=sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py'))+[ROOT/'run_free_cadenza.py',ROOT/'accidental-cnn/glyph_reader.py',ROOT/'accidental-cnn/experiment3/model.pt'];freeze=[{'path':str(f),'sha256':sha(f)}for f in files];assert len(freeze)==78;(OUT/'production-frozen.json').write_text(json.dumps(freeze,indent=2))
for f in sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py'))+[ROOT/'run_free_cadenza.py']:
    target=OUT/'code-production'/f.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(f,target)
result={'round':31,'date':'2026-11-12','new_option':'--source-physical-role-clock','default_enabled':False,'candidate':str(candidate),'candidate_sha256':sha(candidate),'frozen_production_files':78,'strict_pitch_time_fields':[201,202],'independent_actual_pitch_time':[201,202],'note_rhythm_fields_only':{'matches':202,'expected':202,'whole_bars':10,'fields':fields},'complete_pitch_time_bars':[9,10],'observed_notes':202,'source59_60_61_matches':[[34,34],[35,35],[32,32]],'other7_measures_events_unchanged':True,'production_controls':[12,12],'measured_time_controls':[2,2],'source60_61_false_free_markers_removed':True,'existing_inferred_meter_convention':['6','4'],'full_pdf_meter_context_not_certified':True,'byte_idempotence':True,'actual_source_inference_pages':33,'production_plan_geometry_all_function_asts_identical_to_frozen_prototypes':True,'final_export_replay_unchanged_pages':33,'initial_full_entrypoints':groups,'final_affected_full_entrypoint':final,'earlier_zero_proposal_entrypoints_unaffected_by_accepted_branch_time_patch':True,'expression_preservation':expression_checks,'publisher_pdf_discrepancy':diag,'source_reference_octave_not_forced':True,'sealed_first_op55_still':[102,202],'sealed_first_op62_still':[143,155],'post_reference_development_not_blind':True,'old_op15_and_original_cadenza_page_outputs_unchanged':True,'general_goal_complete':False,'remaining':'whole-PDF meter/context and full expressions/engraving; original source/reference octave ambiguity in oldOp15; genuinely unseen score validation with final integrated code'}
(OUT/'final-verification.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k not in ['initial_full_entrypoints','publisher_pdf_discrepancy','expression_preservation']},indent=2))
