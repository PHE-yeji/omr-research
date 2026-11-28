"""Retain round13 bundle and add final source identities/current evidence."""
import hashlib,json,shutil,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round14';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
files=sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py'))+[ROOT/'run_score.py',ROOT/'run_free_cadenza.py',ROOT/'run_audiveris_reuse.py',ROOT/'accidental-cnn/glyph_reader.py',ROOT/'accidental-cnn/experiment.py']
manifest=[]
for p in files:
    q=OUT/'code'/p.relative_to(ROOT);q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,q)
    manifest.append({'path':str(p),'snapshot':str(q),'sha256':sha(p)})
(OUT/'final-code-manifest.json').write_text(json.dumps(manifest,indent=2))
frozen=json.loads((OUT/'final-verified/frozen.json').read_text());assert all(sha(Path(x['path']))==x['sha256']for x in frozen)
controls=json.loads((OUT/'source-controls/frozen.json').read_text());assert all(sha(Path(x['path']))==x['sha256']for x in controls)
inference=json.loads((OUT/'new-work/frozen-before-new-work.json').read_text());later=[]
for x in inference:
    p=Path(x['path'])
    if sha(p)==x['sha256']:continue
    q=OUT/'new-work/code'/p.relative_to(ROOT);assert q.exists()and sha(q)==x['sha256'];later.append(str(p))
assert later==[str(ROOT/'rhythm/source_cadenza.py')]
op53=json.loads((OUT/'op53-new-entrypoint-evaluation.json').read_text());native=json.loads((OUT/'native-owned-final/results.json').read_text())
assert op53['old_selected_checks_passed']==51 and op53['all_four_cadenzas_pass']and native['exact_native_matches']==242 and native['all_four_native_pass']
included={}
def include(p):
    if p.is_file()and p.suffix not in ['.pyc','.zip']and '__pycache__'not in p.parts:
        included['general-omr/'+p.relative_to(ROOT).as_posix()]=p
for p in OUT.rglob('*'):include(p)
for p in files:include(p)
for name in ['report.html','report-round13.html','report-preview.png','evaluation-summary.json','evaluation-summary-round13.json','README.md','NEXT.md','ACCEPTANCE.md']:
    include(ROOT/name)
include(ROOT/'reference/op45-cadenza256-manual-author-source.json')
archive=ROOT/'general-omr-round14-op53-51-cadenza242-native-tested-20261111.zip'
assert not archive.exists(),'Preserve prior delivered archives'
with zipfile.ZipFile(ROOT/'general-omr-round13-reusable-mozart230-pathetique267-tested-20261111.zip')as old,zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6)as z:
    for item in old.infolist():
        if item.filename not in included:z.writestr(item,old.read(item.filename))
    for name,p in sorted(included.items()):z.write(p,name)
with zipfile.ZipFile(archive)as z:
    assert z.testzip()is None;assert len(z.namelist())==len(set(z.namelist()))
    for p in files:assert hashlib.sha256(z.read('general-omr/'+p.relative_to(ROOT).as_posix())).hexdigest()==sha(p)
    for page in range(1,15):
        p=OUT/'final-verified'/f'op53-page-{page:02}'/'candidate.musicxml'
        assert z.read('general-omr/'+p.relative_to(ROOT).as_posix())==p.read_bytes()
    result={'archive':str(archive),'bytes':archive.stat().st_size,'members':len(z.namelist()),'crc_valid':True,
        'final_source_files_match':len(files),'final_source_and_regression_frozen_files_match':len(frozen),
        'original_selected_checks':51,'original_complete_cadenza_native_events':242,
        'new_work_free_cadenza_native_matches':216,'new_work_expected_events':256,
        'new_work_frozen_files_at_inference':len(inference),'known_later_inference_file_changes_with_exact_snapshots':later,
        'general_goal_complete':False,'standalone_installer':False}
assert all(sha(Path(x['path']))==x['sha256']for x in manifest)
(OUT/'delivery-integrity.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
