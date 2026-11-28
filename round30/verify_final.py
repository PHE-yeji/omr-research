import ast,copy,hashlib,json,shutil,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round9'),str(ROOT.parent/'optimal-omr/scripts')]
from run_checks import schema
from lxml import etree
from xml_events import analyze
load=lambda p:json.loads((ROOT/p).read_text());OUT=ROOT/'round30';validator=schema()
entry=[load(f'round30/entrypoints/results-{i}.json')for i in [0,1]];assert [r['completed']for r in entry]==[2,3]
for group in entry:
    assert group['completed']==group['total']
    for row in group['rows']:
        candidate=Path(row['candidate']);assert candidate.read_bytes()==Path(row['expected']).read_bytes();validator.assertValid(etree.parse(str(candidate)))
        manifest=json.loads((candidate.parent.parent/'manifest.json').read_text())
        for f in manifest['code']:assert hashlib.sha256(Path(f['path']).read_bytes()).hexdigest()==f['sha256'],f['path']
ctrl=[load(f'round30/production-controls-{i}/results.json')for i in [0,1]];assert all(r['all_passed']for r in ctrl)and sum(r['passed']for r in ctrl)==12
ev=load('round30/development-evaluation.json');assert ev['strict_matches']==ev['native_matches']==122 and ev['complete_bars']==6 and ev['rows'][0]['strict_matches']==23 and ev['untouched_other9_measures']
assert load('round30/production-audit.json')['idempotent_byte_identity']
reg=load('round30/regression-verification.json');assert reg['actual_source_inference_pages']==33 and reg['byte_identical_pages']==33
getplan=lambda p:next(n for n in ast.parse(p.read_text(encoding='utf-8')).body if isinstance(n,ast.FunctionDef)and n.name=='plan')
assert ast.dump(getplan(OUT/'numbered_clock.py'),include_attributes=False)==ast.dump(getplan(ROOT/'rhythm/source_numbered_clock.py'),include_attributes=False)
candidate=Path(entry[0]['rows'][1]['candidate']);before=ROOT/'round29/unseen-op55no2/first-inference/page-05/source.candidate.musicxml';assert hashlib.sha256(before.read_bytes()).hexdigest()=='49ab3ab06653db029d7c12999d19e6b27cd55d45d64d8063fec34956f0fd5044'
assert hashlib.sha256((ROOT/'round28/unseen-op62/first-inference/page-06/source.candidate.musicxml').read_bytes()).hexdigest()=='6f043c444a3d4c77a4c1b7f7ee79e623883e9549ad9b116be9c2829475804b03'
# All original non-rhythm note children, including accidentals and slurs,
# must survive the corrected measure in the same physical reading order.
aa=ET.parse(before).find('part/measure');bb=ET.parse(candidate).find('part/measure')
def strip(node):
    n=copy.deepcopy(node)
    for e in n.iter():e.tail=None;e.text=e.text.strip()if e.text and e.text.strip()else None
    for tag in ['duration','type','dot','time-modification','beam','stem']:
        for e in n.findall(tag):n.remove(e)
    for ns in n.findall('notations'):
        for e in ns.findall('tuplet'):ns.remove(e)
        if not len(ns):n.remove(ns)
    return ET.tostring(n)
for staff in ['1','2']:
    assert [strip(n)for n in aa.findall('note')if n.findtext('staff','1')==staff]==[strip(n)for n in bb.findall('note')if n.findtext('staff','1')==staff]
assert [ET.tostring(e).strip()for e in aa.findall('direction')]==[ET.tostring(e).strip()for e in bb.findall('direction')]
layout=load('round30/rendered/written-octave-audit.json');assert layout['changed_measure_octave_layout_23_of_23']and layout['before']['mismatches']==layout['after']['mismatches']and not layout['full_page_layout_certified']
oldfreeze=load('round29/production-frozen.json')
for r in oldfreeze:
    if Path(r['path'])!=ROOT/'run_free_cadenza.py':assert hashlib.sha256(Path(r['path']).read_bytes()).hexdigest()==r['sha256']
files=sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py'))+[ROOT/'run_free_cadenza.py',ROOT/'accidental-cnn/glyph_reader.py',ROOT/'accidental-cnn/experiment3/model.pt'];freeze=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in files];assert len(freeze)==75;(OUT/'production-frozen.json').write_text(json.dumps(freeze,indent=2))
code=OUT/'code'
for p in sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py'))+[ROOT/'run_free_cadenza.py']:
    target=code/p.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target)
result={'round':30,'date':'2026-11-12','candidate':str(candidate),'candidate_sha256':hashlib.sha256(candidate.read_bytes()).hexdigest(),'new_option':'--source-numbered-clock','frozen_production_files':75,'development':{'strict':[122,202],'independent_actual':[122,202],'complete_bars':[6,10],'source58':[23,23],'expected_notes':202,'observed_notes':201,'source58_ratios':[[4,6],[4,6]],'other9_measure_events_unchanged':True,'all_note_pitches_accidentals_and_nonrhythm_notations_preserved':True},'sealed_first_op55_result_still':[102,202],'sealed_first_op62_result_still':[143,155],'not_a_new_blind_success':True,'production_controls':[12,12],'idempotent_byte_identity':True,'actual_source_inference_regression_pages':33,'production_plan_ast_identical_to_frozen_source_inference':True,'production_replay_unchanged_pages':33,'full_entrypoints':entry,'source58_written_sounding_octave_checks':[23,23],'existing_unrelated_full_page_layout_audit':[200,201],'source_numbered_clock_scope':'one monophonic role per staff, no rests/graces/chords, complete independent accompaniment and explicit printed counts','full_expression_layout_meter_certified':False,'candidate_meter_still_inferred':['6','4'],'ambiguous_fragments_are_not_full_inventory_certification':True,'general_goal_complete':False,'remaining':'Op55 source59-61 numbered quintuplets with held polyphonic principals, missing/extra and pitch63, page/document meter and full expression/layout; Op15 four octave ambiguities; further truly unseen validation'}
(OUT/'final-verification.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k!='full_entrypoints'},indent=2))
