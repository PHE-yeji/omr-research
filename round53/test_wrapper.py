import hashlib,json,subprocess,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round53/wrapper-controls';OUT.mkdir(exist_ok=False);runner=ROOT/'run_source_supported.py';pdf=ROOT/'round47/schumann-traumerei-op15no7-noctave.pdf';records=[];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(name,args):
    r=subprocess.run([sys.executable,'-X','utf8',str(runner),*args],capture_output=True,text=True,encoding='utf-8',errors='replace');(OUT/(name+'.log')).write_text(r.stdout+'\n'+r.stderr);assert r.returncode!=0,(name,r.stdout[-1000:]);records.append({'name':name,'passed':True,'exit_code':r.returncode})
nonempty=OUT/'nonempty';nonempty.mkdir();(nonempty/'keep.txt').write_text('preserve');run('nonempty_output_refused',['--pdf',str(pdf),'--out',str(nonempty)]);assert(nonempty/'keep.txt').read_text()=='preserve'
run('wrong_pdf_baseline_refused',['--pdf',str(pdf),'--out',str(OUT/'wrong-pdf'),'--cached-baseline',str(ROOT/'round45/entrypoint-final/baseline')])
source=json.loads((ROOT/'round52/actual-complete-schumann-v3/baseline/manifest.json').read_text());source['pages'][0]['source_image_sha256']='0'*64;bad=OUT/'bad-page-baseline';bad.mkdir();(bad/'manifest.json').write_text(json.dumps(source));run('source_page_hash_refused',['--pdf',str(pdf),'--out',str(OUT/'wrong-page'),'--cached-baseline',str(bad)])
a=ROOT/'round53/disabled-chord-schumann/candidate.musicxml';b=ROOT/'round52/actual-complete-schumann-v3/candidate.musicxml';assert a.read_bytes()==b.read_bytes();records.append({'name':'disabled_chord_exact_previous52_bytes','passed':True})
first=json.loads((ROOT/'round47/first-seal.json').read_text());assert sha(first['candidate'])==first['candidate_sha256']and all(sha(r['candidate'])==r['sha256']for r in first['pages']);records.append({'name':'original_frozen_first_predictions_unchanged','passed':True})
old=json.loads((ROOT/'round45/stack-final-frozen.json').read_text());assert len(old)==186 and all(sha(r['path'])==r['sha256']for r in old);records.append({'name':'original186_code_model_fonts_unchanged','passed':True})
names=['source_chord_inventory.py','source_chord_partition.py','source_stem_chord_clock.py','source_stem_chord_export.py'];assert all((ROOT/'round53'/n).read_bytes()==(ROOT/'experimental'/n).read_bytes()for n in names);records.append({'name':'four_integrated_modules_exact_development','passed':True})
for directory in ['cached-complete-schumann','cached-complete-mendelssohn-v2']:
    manifest=json.loads((ROOT/'round53'/directory/'manifest.json').read_text());frozen=json.loads((ROOT/'round53'/directory/'frozen-inputs.json').read_text());assert manifest['cached_baseline']and not manifest['prefix_reinferred']and all(p['upstream_stage_reused_with_hash_checks']for p in manifest['pages']);assert all(sha(r['path'])==r['sha256']for r in frozen)
records.append({'name':'cache_runs_all_pages_explicit_reuse_hashes_unchanged','passed':True})
(OUT/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'total':len(records),'records':records},indent=2));print('passed',len(records))
