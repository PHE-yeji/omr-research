import hashlib,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round54/wrapper-controls';OUT.mkdir(exist_ok=False);runner=ROOT/'run_source_supported.py';pdf=ROOT/'round34/unseen-new-work/mendelssohn-op19no1-noctave.pdf';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();records=[]
def record(name,passed):records.append({'name':name,'passed':bool(passed)});assert passed,name
def run(name,args):
    r=subprocess.run([sys.executable,'-X','utf8',str(runner),*args],capture_output=True,text=True,encoding='utf-8',errors='replace');(OUT/(name+'.log')).write_text(r.stdout+'\n'+r.stderr);record(name,r.returncode!=0)
nonempty=OUT/'nonempty';nonempty.mkdir();(nonempty/'keep.txt').write_text('preserve');run('nonempty_output_refused',['--pdf',str(pdf),'--out',str(nonempty)]);assert(nonempty/'keep.txt').read_text()=='preserve'
run('different_pdf_baseline_refused',['--pdf',str(pdf),'--out',str(OUT/'wrong-pdf'),'--cached-baseline',str(ROOT/'round53/actual-complete-schumann/baseline')])
source=json.loads((ROOT/'round45/entrypoint-final/baseline/manifest.json').read_text());source['pages'][0]['source_image_sha256']='0'*64;bad=OUT/'tampered-baseline';bad.mkdir();(bad/'manifest.json').write_text(json.dumps(source));run('changed_page_hash_refused',['--pdf',str(pdf),'--out',str(OUT/'changed-page'),'--cached-baseline',str(bad)])
a=ROOT/'round54/disabled-document-ties/candidate.musicxml';b=ROOT/'round53/cached-complete-mendelssohn-v2/candidate.musicxml';record('disabled_document_ties_exact_previous53_bytes',a.read_bytes()==b.read_bytes())
a=ROOT/'round54/cached-complete-schumann/candidate.musicxml';b=ROOT/'round53/actual-complete-schumann/candidate.musicxml';record('complete_schumann_unchanged_bytes',a.read_bytes()==b.read_bytes())
names=['source_open_tie_curve.py','source_tie_sign_exclusion.py','source_document_ties.py','source_document_ties_export.py'];record('four_integrated_modules_equal_development',all((ROOT/'experimental'/n).read_bytes()==(ROOT/'round54'/n).read_bytes()for n in names))
old=json.loads((ROOT/'round45/stack-final-frozen.json').read_text());record('original186_code_model_font_entries_unchanged',len(old)==186 and all(sha(r['path'])==r['sha256']for r in old))
first=json.loads((ROOT/'round47/first-seal.json').read_text());record('original47_first_predictions_unchanged',sha(first['candidate'])==first['candidate_sha256']and all(sha(r['candidate'])==r['sha256']for r in first['pages']))
for runname in ['cached-complete-mendelssohn','cached-complete-schumann','disabled-document-ties']:
    m=json.loads((ROOT/'round54'/runname/'manifest.json').read_text());frozen=json.loads((ROOT/'round54'/runname/'frozen-inputs.json').read_text());assert len(frozen)==202 and all(sha(r['path'])==r['sha256']for r in frozen);assert m['cached_baseline']and not m['prefix_reinferred']and all(r['upstream_stage_reused_with_hash_checks']for r in m['pages'])
record('all_cached_run_202hashes_and_reuse_markers_match',True)
(OUT/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'total':len(records),'records':records},indent=2));print('passed',len(records))
