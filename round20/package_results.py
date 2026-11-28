"""Archive a failed frozen evaluation with immutable first-run identities."""
import hashlib,json,shutil,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round20';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
frozen=json.loads((OUT/'new-work/frozen-before-new-work.json').read_text());assert all(sha(Path(r['path']))==r['sha256']for r in frozen)
first=json.loads((OUT/'new-work/first-inference-frozen-result.json').read_text());assert sha(Path(first['candidate']))==first['candidate_sha256']
files=sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py'))+[ROOT/'run_score.py',ROOT/'run_free_cadenza.py',ROOT/'run_audiveris_reuse.py',ROOT/'accidental-cnn/glyph_reader.py',ROOT/'accidental-cnn/experiment.py']
code=[]
for p in files:
    q=OUT/'code'/p.relative_to(ROOT);q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,q);code.append({'path':str(p),'snapshot':str(q),'sha256':sha(p)})
(OUT/'final-code-manifest.json').write_text(json.dumps(code,indent=2));included={}
def include(p):
    if p.is_file()and p.suffix not in ['.zip','.pyc']and '__pycache__'not in p.parts:included['general-omr/'+p.relative_to(ROOT).as_posix()]=p
for p in OUT.rglob('*'):include(p)
for p in files:include(p)
for name in ['report.html','report-round19.html','report-preview.png','evaluation-summary.json','evaluation-summary-round19.json','README.md','NEXT.md','ACCEPTANCE.md']:include(ROOT/name)
archive=ROOT/'general-omr-round20-frozen-op15-failure-20261112.zip';assert not archive.exists(),'Preserve existing archives'
with zipfile.ZipFile(ROOT/'general-omr-round19-ornament34-inventory-tested-20261112.zip')as old,zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6)as z:
    for e in old.infolist():
        if e.filename not in included:z.writestr(e,old.read(e.filename))
    for name,p in sorted(included.items()):z.write(p,name)
with zipfile.ZipFile(archive)as z:
    assert z.testzip()is None;assert len(z.namelist())==len(set(z.namelist()))
    for p in files:assert hashlib.sha256(z.read('general-omr/'+p.relative_to(ROOT).as_posix())).hexdigest()==sha(p)
    p=Path(first['candidate']);assert z.read('general-omr/'+p.relative_to(ROOT).as_posix())==p.read_bytes()
    result={'archive':str(archive),'bytes':archive.stat().st_size,'members':len(z.namelist()),'crc_valid':True,'source_files_match':len(files),
      'frozen_files_unchanged':len(frozen),'first_candidate_immutable':True,'new_work_source_notes':244,'new_work_output_notes':239,'new_work_native_written_matches':120,'expected_timed_notes':237,
      'isolated_development_native_written_matches':122,'prototype_controls':6,'frozen_unseen_page_pass':False,'prototype_integrated':False,'general_goal_complete':False,'standalone_installer':False}
(OUT/'delivery-integrity.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
