"""Verified source inventory artifact; retain prior exact-rhythm evidence."""
import hashlib,json,shutil,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round19';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
files=sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py'))+[ROOT/'run_score.py',ROOT/'run_free_cadenza.py',ROOT/'run_audiveris_reuse.py',ROOT/'accidental-cnn/glyph_reader.py',ROOT/'accidental-cnn/experiment.py']
manifest=[]
for p in files:
    q=OUT/'code'/p.relative_to(ROOT);q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,q);manifest.append({'path':str(p),'snapshot':str(q),'sha256':sha(p)})
(OUT/'final-code-manifest.json').write_text(json.dumps(manifest,indent=2))
actual=json.loads((OUT/'op27-full-entry/manifest.json').read_text());assert all(sha(Path(r['path']))==r['sha256']for r in actual['code'])
assert all(sha(Path(r['path']))==r['sha256']for r in json.loads((OUT/'production-frozen.json').read_text()))
verification=json.loads((OUT/'final-verification.json').read_text());assert verification['native_pitch_inventory']==34
included={}
def include(p):
    if p.is_file()and p.suffix not in['.zip','.pyc']and '__pycache__'not in p.parts:included['general-omr/'+p.relative_to(ROOT).as_posix()]=p
for p in OUT.rglob('*'):include(p)
for p in files:include(p)
for name in ['report.html','report-round18.html','report-preview.png','evaluation-summary.json','evaluation-summary-round18.json','README.md','NEXT.md','ACCEPTANCE.md','reference/op27-bar60-34-source-inventory.json']:include(ROOT/name)
archive=ROOT/'general-omr-round19-ornament34-inventory-tested-20261112.zip';assert not archive.exists(),'Preserve delivered archives'
with zipfile.ZipFile(ROOT/'general-omr-round18-partial30-written-tested-20261111.zip')as old,zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6)as z:
    for entry in old.infolist():
        if entry.filename not in included:z.writestr(entry,old.read(entry.filename))
    for name,p in sorted(included.items()):z.write(p,name)
with zipfile.ZipFile(archive)as z:
    assert z.testzip()is None;assert len(z.namelist())==len(set(z.namelist()))
    for p in files:assert hashlib.sha256(z.read('general-omr/'+p.relative_to(ROOT).as_posix())).hexdigest()==sha(p)
    for row in actual['pages']:
        p=Path(row['candidate']);assert z.read('general-omr/'+p.relative_to(ROOT).as_posix())==p.read_bytes()
    result={'archive':str(archive),'bytes':archive.stat().st_size,'members':len(z.namelist()),'crc_valid':True,'final_source_files_match':len(files),
      'actual_pdf_input_pages':6,'whole_development_passage_pitch_inventory':34,'native_pitch_inventory':34,'small_note_timing_certified':False,
      'actual_feature_enabled_prior_cases_byte_identical':3,'new_source_controls':22,'general_goal_complete':False,'standalone_installer':False}
(OUT/'delivery-integrity.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
