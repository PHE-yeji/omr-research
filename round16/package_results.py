"""Preserve round15 archive and add reproducible round16 sources/evidence."""
import hashlib,json,shutil,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round16';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
files=sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py'))+[ROOT/'run_score.py',ROOT/'run_free_cadenza.py',ROOT/'run_audiveris_reuse.py',ROOT/'accidental-cnn/glyph_reader.py',ROOT/'accidental-cnn/experiment.py']
manifest=[]
for p in files:
    q=OUT/'code'/p.relative_to(ROOT);q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,q);manifest.append({'path':str(p),'snapshot':str(q),'sha256':sha(p)})
(OUT/'final-code-manifest.json').write_text(json.dumps(manifest,indent=2))
actual=json.loads((OUT/'op27-full-entry-final/manifest.json').read_text());assert all(sha(Path(r['path']))==r['sha256']for r in actual['code'])
for directory in ['document-meter-controls-final','source-context-controls-v2']:
    assert all(sha(Path(r['path']))==r['sha256']for r in json.loads((OUT/directory/'frozen.json').read_text()))
included={}
def include(p):
    if p.is_file()and p.suffix not in['.zip','.pyc']and '__pycache__'not in p.parts:included['general-omr/'+p.relative_to(ROOT).as_posix()]=p
for p in OUT.rglob('*'):include(p)
for p in files:include(p)
for name in ['report.html','report-round15.html','report-preview.png','evaluation-summary.json','evaluation-summary-round15.json','README.md','NEXT.md','ACCEPTANCE.md']:include(ROOT/name)
archive=ROOT/'general-omr-round16-source-meter-op27-28-tested-20261111.zip';assert not archive.exists(),'Preserve delivered archives'
with zipfile.ZipFile(ROOT/'general-omr-round15-op45-256-regression33-tested-20261111.zip')as old,zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6)as z:
    for entry in old.infolist():
        if entry.filename not in included:z.writestr(entry,old.read(entry.filename))
    for name,p in sorted(included.items()):z.write(p,name)
with zipfile.ZipFile(archive)as z:
    assert z.testzip()is None;assert len(z.namelist())==len(set(z.namelist()))
    for p in files:assert hashlib.sha256(z.read('general-omr/'+p.relative_to(ROOT).as_posix())).hexdigest()==sha(p)
    for row in actual['pages']:
        p=Path(row['candidate']);assert z.read('general-omr/'+p.relative_to(ROOT).as_posix())==p.read_bytes()
    result={'archive':str(archive),'bytes':archive.stat().st_size,'members':len(z.namelist()),'crc_valid':True,'final_source_files_match':len(files),
            'actual_pdf_input_pages':6,'meter_changes':8,'op27_native_source_notes':28,'current_op45_native_events_retained':256,
            'op53_checks_retained':51,'op53_native_events_retained':242,'new_controls':20,'general_goal_complete':False,'standalone_installer':False}
(OUT/'delivery-integrity.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
