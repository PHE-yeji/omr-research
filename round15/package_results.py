"""Keep historical artifacts and add the frozen round15 sources and evidence."""
import hashlib,json,shutil,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round15'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
files=sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py'))+[ROOT/'run_score.py',ROOT/'run_free_cadenza.py',ROOT/'run_audiveris_reuse.py',ROOT/'accidental-cnn/glyph_reader.py',ROOT/'accidental-cnn/experiment.py']
manifest=[]
for p in files:
    q=OUT/'code'/p.relative_to(ROOT);q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,q)
    manifest.append({'path':str(p),'snapshot':str(q),'sha256':sha(p)})
(OUT/'final-code-manifest.json').write_text(json.dumps(manifest,indent=2))
for name in ['prior-regression','source-controls','prior-source-controls']:
    assert all(sha(Path(r['path']))==r['sha256'] for r in json.loads((OUT/name/'frozen.json').read_text()))
included={}
def include(p):
    if p.is_file() and p.suffix not in ['.zip','.pyc'] and '__pycache__' not in p.parts:included['general-omr/'+p.relative_to(ROOT).as_posix()]=p
for p in OUT.rglob('*'):include(p)
for p in files:include(p)
for name in ['report.html','report-round14.html','report-preview.png','evaluation-summary.json','evaluation-summary-round14.json','README.md','NEXT.md','ACCEPTANCE.md','reference/op45-cadenza256-source-checked-v2.json']:include(ROOT/name)
archive=ROOT/'general-omr-round15-op45-256-regression33-tested-20261111.zip'
assert not archive.exists(),'Preserve delivered archives'
with zipfile.ZipFile(ROOT/'general-omr-round14-op53-51-cadenza242-native-tested-20261111.zip') as old,zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for item in old.infolist():
        if item.filename not in included:z.writestr(item,old.read(item.filename))
    for name,p in sorted(included.items()):z.write(p,name)
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None;assert len(z.namelist())==len(set(z.namelist()))
    for p in files:assert hashlib.sha256(z.read('general-omr/'+p.relative_to(ROOT).as_posix())).hexdigest()==sha(p)
    for p in [OUT/'runner-op45-final/page-04/source.candidate.musicxml',ROOT/'reference/op45-cadenza256-source-checked-v2.json']:
        assert z.read('general-omr/'+p.relative_to(ROOT).as_posix())==p.read_bytes()
    result={'archive':str(archive),'bytes':archive.stat().st_size,'members':len(z.namelist()),'crc_valid':True,'final_source_files_match':len(files),'op45_native_events':256,'op53_checks':51,'op53_native_events':242,'regression_pages_byte_identical':33,'source_controls':25,'general_goal_complete':False,'standalone_installer':False}
(OUT/'delivery-integrity.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
