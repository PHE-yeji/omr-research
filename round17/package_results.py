"""Preserve round16 history and add final measured60 source/evidence snapshot."""
import hashlib,json,shutil,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round17';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
files=sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py'))+[ROOT/'run_score.py',ROOT/'run_free_cadenza.py',ROOT/'run_audiveris_reuse.py',ROOT/'accidental-cnn/glyph_reader.py',ROOT/'accidental-cnn/experiment.py']
manifest=[]
for p in files:
    q=OUT/'code'/p.relative_to(ROOT);q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,q);manifest.append({'path':str(p),'snapshot':str(q),'sha256':sha(p)})
(OUT/'final-code-manifest.json').write_text(json.dumps(manifest,indent=2))
actual=json.loads((OUT/'op27-full-entry/manifest.json').read_text());assert all(sha(Path(r['path']))==r['sha256']for r in actual['code'])
assert all(sha(Path(r['path']))==r['sha256']for r in json.loads((OUT/'final-controls-frozen.json').read_text()))
included={}
def include(p):
    if p.is_file()and p.suffix not in['.zip','.pyc']and '__pycache__'not in p.parts:included['general-omr/'+p.relative_to(ROOT).as_posix()]=p
for p in OUT.rglob('*'):include(p)
for p in files:include(p)
for name in ['report.html','report-round16.html','report-preview.png','evaluation-summary.json','evaluation-summary-round16.json','README.md','NEXT.md','ACCEPTANCE.md','reference/op27-bar52-60-source-checked.json']:include(ROOT/name)
archive=ROOT/'general-omr-round17-measured60-native-tested-20261111.zip';assert not archive.exists(),'Preserve delivered archives'
with zipfile.ZipFile(ROOT/'general-omr-round16-source-meter-op27-28-tested-20261111.zip')as old,zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6)as z:
    for entry in old.infolist():
        if entry.filename not in included:z.writestr(entry,old.read(entry.filename))
    for name,p in sorted(included.items()):z.write(p,name)
with zipfile.ZipFile(archive)as z:
    assert z.testzip()is None;assert len(z.namelist())==len(set(z.namelist()))
    for p in files:assert hashlib.sha256(z.read('general-omr/'+p.relative_to(ROOT).as_posix())).hexdigest()==sha(p)
    for row in actual['pages']:
        p=Path(row['candidate']);assert z.read('general-omr/'+p.relative_to(ROOT).as_posix())==p.read_bytes()
    result={'archive':str(archive),'bytes':archive.stat().st_size,'members':len(z.namelist()),'crc_valid':True,'final_source_files_match':len(files),
     'actual_pdf_input_pages':6,'whole_development_measure_native_notes':60,'original_selected_checks':51,'original_cadenza_native_events':242,'op45_native_events_retained':256,
     'old33pages_byte_identical':True,'source_counterfactuals':{'new_parallel':13,'new_fingering':4,'prior_long':14,'prior_op45':11,'full_fingering_erasure':True},
     'windows_fonts_redistributed':False,'general_goal_complete':False,'standalone_installer':False}
(OUT/'delivery-integrity.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
