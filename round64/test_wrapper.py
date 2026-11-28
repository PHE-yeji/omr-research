import json,subprocess,sys,xml.etree.ElementTree as ET
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_document_ties import sha
O=R/'round64/wrapper-controls';O.mkdir(exist_ok=False);records=[];runner=R/'run_source_supported.py';pdf=R/'round61/new-work-satie/satie-gymnopedie-1-noctave.pdf'
def check(name,ok):
 records.append({'name':name,'passed':bool(ok)});(O/'progress.json').write_text(json.dumps(records,indent=2));assert ok,name
def refuses(name,args):
 q=subprocess.run([sys.executable,'-X','utf8',str(runner),*args],capture_output=True,text=True,encoding='utf-8',errors='replace');(O/(name+'.log')).write_text(q.stdout+'\n'+q.stderr);check(name,q.returncode!=0)
folder=O/'nonempty';folder.mkdir();(folder/'keep.txt').write_text('keep');refuses('nonempty_output_refused',['--pdf',str(pdf),'--out',str(folder)]);assert(folder/'keep.txt').read_text()=='keep'
refuses('wrong_pdf_cache_refused',['--pdf',str(pdf),'--out',str(O/'wrong-pdf'),'--cached-baseline',str(R/'round54/actual-complete-mendelssohn/baseline')])
bad=O/'bad-page-baseline';bad.mkdir();m=json.loads((R/'round61/new-work-satie/first-inference/baseline/manifest.json').read_text());m['pages'][0]['source_image_sha256']='0'*64;(bad/'manifest.json').write_text(json.dumps(m));refuses('changed_page_hash_refused',['--pdf',str(pdf),'--out',str(O/'wrong-page'),'--cached-baseline',str(bad)])
check('disabled_reflow_exact_previous63_satie_bytes',(R/'round64/disabled-pitch-preserving-reflow/candidate.musicxml').read_bytes()==(R/'round63/actual-complete-satie/candidate.musicxml').read_bytes())
for name,path in [('schumann','round63/cached-complete-schumann-v2'),('mendelssohn','round63/cached-complete-mendelssohn')]:check('cached_'+name+'_exact_round63_bytes',(R/'round64'/('cached-complete-schumann' if name=='schumann' else 'cached-complete-mendelssohn')/'candidate.musicxml').read_bytes()==(R/path/'candidate.musicxml').read_bytes())
freeze=json.loads((R/'round64/stack-integrated-frozen.json').read_text());check('all261_frozen_inputs_unchanged',len(freeze)==261 and all(sha(q['path'])==q['sha256']for q in freeze))
old=json.loads((R/'round63/stack-final-frozen.json').read_text());changed={'run_source_supported.py','source_recovered_chord_clock.py','source_recovered_chord_export.py'};check('previous258_other_inputs_unchanged',sum(Path(q['path']).name not in changed and sha(q['path'])==q['sha256']for q in old)==258)
proto=json.loads((R/'round64/prototype-frozen.json').read_text());check('two_owning_modules_equal_frozen_development',len(proto)==2 and all(sha(q['path'])==q['sha256']and Path(q['path']).read_bytes()==(R/'experimental'/Path(q['path']).name).read_bytes()for q in proto))
original=json.loads((R/'round45/stack-final-frozen.json').read_text());check('original186_production_model_font_inputs_unchanged',len(original)==186 and all(sha(q['path'])==q['sha256']for q in original))
for name,sealpath in [('schumann',R/'round47/first-seal.json'),('satie',R/'round61/new-work-satie/first-seal.json')]:
 s=json.loads(sealpath.read_text());check('original_'+name+'_first_predictions_unchanged',sha(s['candidate'])==s['candidate_sha256']and all(sha(q['candidate'])==q['sha256']for q in s['pages']))
for name in ['disabled-pitch-preserving-reflow','cached-complete-schumann','cached-complete-mendelssohn']:
 m=json.loads((R/'round64'/name/'manifest.json').read_text());f=json.loads((R/'round64'/name/'frozen-inputs.json').read_text());assert len(f)==261 and all(sha(q['path'])==q['sha256']for q in f)and m['cached_baseline']and not m['prefix_reinferred']and all(q['upstream_stage_reused_with_hash_checks']for q in m['pages'])
check('all_cached_run_markers_and_hashes_verified',True)
m=json.loads((R/'round64/actual-complete-satie/manifest.json').read_text());check('original_complete_satie_pdf_actually_reinferred',m['complete_pdf_pages']==2 and not m['cached_baseline']and m['prefix_reinferred']and all(not q['upstream_stage_reused_with_hash_checks']for q in m['pages']))
normal=lambda p:ET.tostring(ET.parse(p).getroot());check('actual_output_equals_source_development',normal(R/'round64/actual-complete-satie/candidate.musicxml')==normal(R/'round64/assembled-development-v1/candidate.musicxml'))
check('pitch_preserving_reflow_enabled',m['source_pitch_preserving_reflow_enabled']);disabled=json.loads((R/'round64/disabled-pitch-preserving-reflow/manifest.json').read_text());check('disabled_option_persisted',not disabled['source_pitch_preserving_reflow_enabled']);check('document_only_added_expected_close',m['source_supported_document_volta_changes']==[{'start_measure':40,'end_measure':47,'ending_number':'2','type':'discontinue'}])
(O/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'records':records},indent=2));print('passed',len(records))

