"""Verify the observations, including known failures, then seal and package."""
import hashlib
import json
import zipfile
from pathlib import Path
from PIL import Image

D=Path(__file__).resolve().parent
ROOT=D.parent
load=lambda p:json.loads(p.read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
results=load(D/'evaluation-v1/results.json')
assert len(results['cases'])==8
assert all(x['xsd_valid']==(x['engine']=='copisteria')for x in results['cases'])
for case,count in [('clean-3-8',26),('clean-2-4',22)]:
    row=next(x for x in results['cases']if(x['case'],x['engine'],x['variant'])==(case,'homr','original'))
    assert row['strict_measure_events_equal']and row['entire_file_music21_import_core_equal']
    assert row['sequence_comparison']['edit_distance']==0 and row['actual_pitched_notes']==count
    assert row['midi']['pitch_onset_and_duration_within_one_tick']
photo=next(x for x in results['cases']if(x['case'],x['engine'],x['variant'])==('book-photo','homr','right-crop'))
assert photo['sequence_comparison']['edit_distance']==0 and photo['actual_pitched_notes']==138 and photo['actual_events']==140
assert photo['actual_measures']==37 and not photo['strict_measure_events_equal']
source=Image.open(D/'inputs/book-photo/source.png');crop=load(D/'crop-inputs.json')[0]
assert source.crop(crop['box_xyxy']).tobytes()==Image.open(crop['image']).tobytes()
for inp in load(D/'page-inputs.json'):
    assert sha(Path(inp['image']))==inp['sha256']and sha(Path(inp['original']))==inp['original_sha256']
baseline=load(D/'baseline-seal-v1.json')
for f in baseline:assert sha(Path(f['path']))==f['sha256']
notation=load(D/'notation-audit-v1.json')
assert [len(x['missing_accidental_tags'])for x in notation if x['engine']=='homr'and x['case'].startswith('clean')]==[2,4]
for p in (D/'evaluation-v1').glob('*/layout-01.png'):
    im=Image.open(p).convert('L')
    assert im.getextrema()[0]<100 and sum(1 for x in im.getdata()if x<100)>200,'blank render '+str(p)
preview=load(D/'report-preview-verification-v1.json')
assert preview['articles']==3 and preview['images']==7 and not preview['brokenImages']and not preview['missingFiles']and not preview['overflow']and not preview['mobileOverflow']
verification=dict(inference_runs=8,source_images=3,pixel_preserving_right_crop=True,
                  baseline_files_unchanged=True,baseline_file_count=len(baseline),
                  xsd_valid_outputs=4,xsd_invalid_outputs=4,xsd_invalid_engine='homr',
                  clean_homr_pitched_notes=48,clean_homr_xml_import_and_actual_midi_match=True,
                  cropped_photo_homr_pitched_notes=138,cropped_photo_homr_rest_events=2,
                  cropped_photo_written_event_sequence_equal=True,cropped_photo_measure_structure_equal=False,
                  notation_complete=False,source_expressions_complete=False,general_goal_complete=False)
(D/'checkpoint-verification-v1.json').write_text(json.dumps(verification,indent=2),encoding='utf-8')
handoff=dict(date='2026-11-25',current_priority='Latest user three attached images fully tested',
             general_goal_status='active',report=str(ROOT/'report-round83.html'),
             evaluation=str(D/'evaluation-v1/results.json'),previous_four_score_report=str(ROOT/'report-round82.html'),
             no_live_jobs=True,results=verification,
             remaining=['homr exported accidentals/beams absent; terminal barline wrong',
                        'homr raw XML schema ordering invalid',
                        'Photo: combined repeat/volta creates empty measure; second ending has no stop token',
                        'Photo source expressive marks not fully accepted',
                        'Prior four PDFs/lyrics/free cadenza general goal remains active'],
             inference_note='No inference reads source-reference-v1.json. No model code changed. Raw original and crop predictions retained. Analysis source transcription nonblind; do not label blind test or universal perfection.')
(D/'HANDOFF.json').write_text(json.dumps(handoff,ensure_ascii=False,indent=2),encoding='utf-8')
files=[p for p in D.rglob('*')if p.is_file()and p.suffix not in {'.npz','.npy','.pyc','.zip'}and '__pycache__'not in p.parts and p.name!='checkpoint-files-v1.json']
files.append(ROOT/'report-round83.html')
(D/'checkpoint-files-v1.json').write_text(json.dumps([dict(path=str(p),sha256=sha(p))for p in sorted(files)],indent=2),encoding='utf-8')
files.append(D/'checkpoint-files-v1.json')
archive=D/'three-images-test-round83-v1.zip'
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED)as z:
    for p in sorted(files):z.write(p,p.relative_to(ROOT))
with zipfile.ZipFile(archive)as z:assert z.testzip()is None
print(json.dumps(dict(**verification,archive=str(archive),archive_files=len(files),archive_bytes=archive.stat().st_size),indent=2))
