import json,subprocess,sys,xml.etree.ElementTree as ET
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_document_ties import sha
O=R/'round61/wrapper-controls';O.mkdir(exist_ok=False);records=[];runner=R/'run_source_supported.py';pdf=R/'round47/schumann-traumerei-op15no7-noctave.pdf'
def check(name,ok):
 records.append({'name':name,'passed':bool(ok)});(O/'progress.json').write_text(json.dumps(records,indent=2));assert ok,name
def refuses(name,args):
 q=subprocess.run([sys.executable,'-X','utf8',str(runner),*args],capture_output=True,text=True,encoding='utf-8',errors='replace');(O/(name+'.log')).write_text(q.stdout+'\n'+q.stderr);check(name,q.returncode!=0)
folder=O/'nonempty';folder.mkdir();(folder/'keep.txt').write_text('keep');refuses('nonempty_output_refused',['--pdf',str(pdf),'--out',str(folder)]);assert(folder/'keep.txt').read_text()=='keep'
refuses('wrong_pdf_cache_refused',['--pdf',str(pdf),'--out',str(O/'wrong-pdf'),'--cached-baseline',str(R/'round54/actual-complete-mendelssohn/baseline')])
bad=O/'bad-page-baseline';bad.mkdir();m=json.loads((R/'round60/actual-complete-schumann/baseline/manifest.json').read_text());m['pages'][0]['source_image_sha256']='0'*64;(bad/'manifest.json').write_text(json.dumps(m));refuses('changed_page_hash_refused',['--pdf',str(pdf),'--out',str(O/'wrong-page'),'--cached-baseline',str(bad)])
check('disabled_joint_pass_restores_exact_round60_bytes',(R/'round61/disabled-joint-staff-clock/candidate.musicxml').read_bytes()==(R/'round60/actual-complete-schumann/candidate.musicxml').read_bytes())
check('complete_mendelssohn_exact_round60_bytes',(R/'round61/cached-complete-mendelssohn/candidate.musicxml').read_bytes()==(R/'round60/cached-complete-mendelssohn/candidate.musicxml').read_bytes())
freeze=json.loads((R/'round61/stack-integrated-frozen.json').read_text());check('all252_code_model_font_inputs_unchanged',len(freeze)==252 and all(sha(q['path'])==q['sha256']for q in freeze))
old=json.loads((R/'round60/stack-final-frozen.json').read_text());check('previous248_except_wrapper_unchanged',sum(Path(q['path']).name!='run_source_supported.py'and sha(q['path'])==q['sha256']for q in old)==248)
proto=json.loads((R/'round61/prototype-frozen.json').read_text());check('three_owning_modules_equal_development',len(proto)==3 and all(sha(q['path'])==q['sha256']and Path(q['path']).read_bytes()==(R/'experimental'/Path(q['path']).name).read_bytes()for q in proto))
original=json.loads((R/'round45/stack-final-frozen.json').read_text());check('original186_production_model_font_inputs_unchanged',len(original)==186 and all(sha(q['path'])==q['sha256']for q in original))
first=json.loads((R/'round47/first-seal.json').read_text());check('original_first_predictions_unchanged',sha(first['candidate'])==first['candidate_sha256']and all(sha(q['candidate'])==q['sha256']for q in first['pages']))
for name in ['disabled-joint-staff-clock','cached-complete-mendelssohn']:
 m=json.loads((R/'round61'/name/'manifest.json').read_text());f=json.loads((R/'round61'/name/'frozen-inputs.json').read_text());assert len(f)==252 and all(sha(q['path'])==q['sha256']for q in f)and m['cached_baseline']and not m['prefix_reinferred']and all(q['upstream_stage_reused_with_hash_checks']for q in m['pages'])
check('cached_run_markers_and_hashes_verified',True)
m=json.loads((R/'round61/actual-complete-schumann/manifest.json').read_text());check('original_complete_two_page_pdf_reinferred',not m['cached_baseline']and m['prefix_reinferred']and m['complete_pdf_pages']==2 and all(not q['upstream_stage_reused_with_hash_checks']for q in m['pages']))
normal=lambda p:ET.tostring(ET.parse(p).getroot())
check('actual_output_equals_independent_development',normal(R/'round61/actual-complete-schumann/candidate.musicxml')==normal(R/'round61/assembled-development-v1.musicxml'))
check('rendered_page_equals_actual_output',normal(R/'round61/page1-final-v1.musicxml')==normal(R/'round61/actual-complete-schumann/final-pages/page-01.musicxml'))
(O/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'total':len(records),'records':records},indent=2));print('passed',len(records))
