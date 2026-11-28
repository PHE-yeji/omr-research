"""Extend the retained round12 evidence bundle with current sources/results."""
import hashlib,json,shutil,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round13';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
files=sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py'))+[ROOT/'run_score.py',ROOT/'run_free_cadenza.py',ROOT/'run_audiveris_reuse.py',ROOT/'accidental-cnn/glyph_reader.py',ROOT/'accidental-cnn/experiment.py']
manifest=[]
for p in files:
    q=OUT/'code'/p.relative_to(ROOT);q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,q)
    manifest.append({'path':str(p),'snapshot':str(q),'sha256':sha(p)})
frozen=json.loads((OUT/'new-work/frozen-before-new-work.json').read_text())
assert all(sha(Path(f['path']))==f['sha256']for f in frozen)
(OUT/'final-code-manifest.json').write_text(json.dumps(manifest,indent=2))
metadata={'fork':'fschuh/homr','clone_directory':str(ROOT.parent/'homr-fschuh'),
 'clone_commit':'0b9a9d65ca8623e8e6757f1a83ee39be4542156b',
 'actual_test_source':str(ROOT.parent/'homr-community-tests/source-fschuh'),
 'actual_checkpoint':396,'same_predictions_two_generator_variants':True,
 'critical_source_files_byte_identical':json.loads((OUT/'community-source-identity.json').read_text()),
 'source_url':'https://github.com/fschuh/homr','license':'AGPL-3.0; retain original LICENSE'}
(OUT/'community-provenance.json').write_text(json.dumps(metadata,indent=2))
included={}
def include(p):
    if p.is_file()and p.suffix not in['.pyc','.zip']and '__pycache__'not in p.parts:
        included['general-omr/'+p.relative_to(ROOT).as_posix()]=p
for p in OUT.rglob('*'):include(p)
for name in ['report.html','report-round12.html','report-preview.png','evaluation-summary.json','evaluation-summary-round12.json','README.md','NEXT.md','ACCEPTANCE.md']:
    include(ROOT/name)
for p in files:include(p)
include(ROOT/'reference/mozart-k545-page01-manual-author-source.json')
archive=ROOT/'general-omr-round13-reusable-mozart230-pathetique267-tested-20261111.zip'
assert not archive.exists(),'Do not overwrite delivered evidence archives'
with zipfile.ZipFile(ROOT/'general-omr-round12-clock-short8va-native-tested-20261111.zip')as old,zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6)as z:
    for entry in old.infolist():
        if entry.filename not in included:z.writestr(entry,old.read(entry.filename))
    for name,p in sorted(included.items()):z.write(p,name)
    for rel in ['LICENSE','README.md','homr/music_xml_generator.py','homr/visual_sidecar/tuplet_repairs.py','homr/visual_sidecar/note_values.py','homr/visual_sidecar/timing_repairs.py']:
        z.write(ROOT.parent/'homr-fschuh'/rel,'community-fschuh-source-excerpts/'+rel)
with zipfile.ZipFile(archive)as z:
    assert z.testzip()is None
    assert len(z.namelist())==len(set(z.namelist()))
    for p in files:
        assert hashlib.sha256(z.read('general-omr/'+p.relative_to(ROOT).as_posix())).hexdigest()==sha(p)
    result={'archive':str(archive),'bytes':archive.stat().st_size,'members':len(z.namelist()),'crc_valid':True,
        'all_final_source_files_match':len(files),'new_work_frozen_files_unchanged':len(frozen),'general_goal_complete':False,'standalone_installer':False}
assert all(sha(Path(f['path']))==f['sha256']for f in manifest)
(OUT/'delivery-integrity.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
