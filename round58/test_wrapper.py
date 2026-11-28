import json,subprocess,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_document_ties import sha
OUT=ROOT/'round58/wrapper-controls';OUT.mkdir(exist_ok=False);runner=ROOT/'run_source_supported.py';pdf=ROOT/'round47/schumann-traumerei-op15no7-noctave.pdf';records=[]
def record(name,passed):
    records.append({'name':name,'passed':bool(passed)});(OUT/'progress.json').write_text(json.dumps(records,indent=2));assert passed,name
def refuse(name,args):
    r=subprocess.run([sys.executable,'-X','utf8',str(runner),*args],capture_output=True,text=True,encoding='utf-8',errors='replace');(OUT/(name+'.log')).write_text(r.stdout+'\n'+r.stderr);record(name,r.returncode!=0)
nonempty=OUT/'nonempty';nonempty.mkdir();(nonempty/'keep.txt').write_text('keep');refuse('nonempty_output_refused',['--pdf',str(pdf),'--out',str(nonempty)]);assert(nonempty/'keep.txt').read_text()=='keep'
refuse('different_pdf_baseline_refused',['--pdf',str(pdf),'--out',str(OUT/'wrong-pdf'),'--cached-baseline',str(ROOT/'round54/actual-complete-mendelssohn/baseline')])
bad=OUT/'bad-page-baseline';bad.mkdir();m=json.loads((ROOT/'round55/actual-complete-schumann-v2/baseline/manifest.json').read_text());m['pages'][0]['source_image_sha256']='0'*64;(bad/'manifest.json').write_text(json.dumps(m));refuse('changed_page_hash_refused',['--pdf',str(pdf),'--out',str(OUT/'wrong-page'),'--cached-baseline',str(bad)])
record('disabled_multirole_exact_previous57_bytes',(ROOT/'round58/disabled-multirole-clock/candidate.musicxml').read_bytes()==(ROOT/'round57/actual-complete-schumann/candidate.musicxml').read_bytes())
record('complete_mendelssohn_exact_previous57_bytes',(ROOT/'round58/cached-complete-mendelssohn/candidate.musicxml').read_bytes()==(ROOT/'round57/cached-complete-mendelssohn/candidate.musicxml').read_bytes())
freeze=json.loads((ROOT/'round58/stack-integrated-frozen.json').read_text());record('integrated231_code_model_fonts_unchanged',len(freeze)==231 and all(sha(r['path'])==r['sha256']for r in freeze))
names=['source_extended_stem.py','source_mixed_bodies.py','source_fast_flags.py','source_stem_role_values.py','source_role_inventory.py','source_owned_beam_numerals.py','source_multirole_clock.py','source_multirole_export.py'];record('eight_integrated_modules_equal_development',all((ROOT/'experimental'/n).read_bytes()==(ROOT/'round58'/n).read_bytes()for n in names))
old=json.loads((ROOT/'round45/stack-final-frozen.json').read_text());record('original186_code_model_fonts_unchanged',len(old)==186 and all(sha(r['path'])==r['sha256']for r in old))
first=json.loads((ROOT/'round47/first-seal.json').read_text());record('original_frozen_first_predictions_unchanged',sha(first['candidate'])==first['candidate_sha256']and all(sha(r['candidate'])==r['sha256']for r in first['pages']))
for run in ['disabled-multirole-clock','cached-complete-mendelssohn']:
    m=json.loads((ROOT/'round58'/run/'manifest.json').read_text());f=json.loads((ROOT/'round58'/run/'frozen-inputs.json').read_text());assert len(f)==231 and all(sha(r['path'])==r['sha256']for r in f);assert m['cached_baseline']and not m['prefix_reinferred']and all(r['upstream_stage_reused_with_hash_checks']for r in m['pages'])
record('all_cached_run_hashes_and_explicit_reuse_markers_match',True)
m=json.loads((ROOT/'round58/actual-complete-schumann/manifest.json').read_text());record('complete_two_page_pdf_actually_reinferred',not m['cached_baseline']and m['prefix_reinferred']and m['complete_pdf_pages']==2 and all(not r['upstream_stage_reused_with_hash_checks']for r in m['pages']))
normalize=lambda p:ET.tostring(ET.parse(p).getroot());record('actual_output_equals_latest_independent_development',normalize(ROOT/'round58/actual-complete-schumann/candidate.musicxml')==normalize(ROOT/'round58/assembled-development-v3.musicxml'))
record('rendered_note_clocks_are_final_output',normalize(ROOT/'round58/page1-final-v3.musicxml')==normalize(ROOT/'round58/actual-complete-schumann/final-pages/page-01.musicxml'))
(OUT/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'total':len(records),'records':records},indent=2));print('passed',len(records))
