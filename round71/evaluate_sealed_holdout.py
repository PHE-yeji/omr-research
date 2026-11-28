"""Acquire evaluation-only reference strictly after the first run is sealed."""
import datetime
import collections
import hashlib
import io
import json
import subprocess
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / 'optimal-omr/scripts'))
from xml_events import analyze
CASE = ROOT / 'round71/unseen-prelude-op28-4'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
seal = json.loads((CASE / 'first-run-seal.json').read_text())
assert seal['reference_not_downloaded_before_seal']
assert seal['run_completed'] and seal['candidate']
assert all(sha(r['path']) == r['sha256'] for r in seal['files'])
source = json.loads((CASE / 'source.json').read_text(encoding='utf-8'))
urls = source['reference_urls_recorded_not_downloaded']
assert len(urls) == 1
reference = CASE / 'evaluation-only-reference.musicxml'
mxl = CASE / 'evaluation-only-reference.mxl'
if reference.exists():
    record = json.loads((CASE / 'reference-acquisition.json').read_text())
    assert sha(reference) == record['reference_sha256'] and sha(mxl) == record['mxl_sha256']
    assert sha(CASE / 'first-run-seal.json') == record['first_run_seal_sha256']
else:
    r = requests.get(urls[0], timeout=60)
    r.raise_for_status()
    mxl.write_bytes(r.content)
    with zipfile.ZipFile(io.BytesIO(r.content)) as archive:
        container = ET.fromstring(archive.read('META-INF/container.xml'))
        names = [n.get('full-path') for n in container.iter() if n.tag.endswith('rootfile')]
        assert len(names) == 1
        reference.write_bytes(archive.read(names[0]))
    record = {'downloaded_local': datetime.datetime.now().isoformat(), 'reference_url': urls[0],
              'reference_sha256': sha(reference), 'mxl_sha256': sha(mxl),
              'first_run_seal_sha256': sha(CASE / 'first-run-seal.json'),
              'evaluation_only': True, 'inference_inputs_unchanged': True}
    (CASE / 'reference-acquisition.json').write_text(json.dumps(record, indent=2))
# The owning baseline already normalized schema order and explicit accidentals
# before the reference existed. Verify all other analyzed event fields exactly.
baseline = CASE / 'first-whole-pdf/baseline/page-01'
raw_summary, raw_events = analyze(baseline / 'source.musicxml')
normalized_summary, normalized_events = analyze(baseline / 'candidate.musicxml')
assert raw_summary == normalized_summary and len(raw_events) == len(normalized_events)
differences = []
for i, (raw, normalized) in enumerate(zip(raw_events, normalized_events)):
    changed = {k:[raw[k], normalized[k]] for k in raw if raw[k] != normalized[k]}
    assert set(changed) <= {'accidental'}, changed
    if changed:
        differences.append({'ordinal':i, 'changed':changed})
normalization_audit = {'all_pitch_clock_rest_grace_and_voice_fields_identical':True,
                       'existing_pre_reference_baseline_normalization':True,
                       'raw_schema_failure_retained':'first-model-evaluation.log',
                       'explicit_accidental_label_differences':differences}
(CASE / 'baseline-normalization-audit.json').write_text(json.dumps(normalization_audit, indent=2))
scores = [('first-model', baseline / 'candidate.musicxml'),
          ('first-final', Path(seal['candidate']))]
results = {}
for name, score in scores:
    output = CASE / (name + '-evaluation.json')
    with (CASE / (name + '-evaluation-v2.log')).open('x', encoding='utf-8') as log:
        subprocess.run([sys.executable, '-X', 'utf8', str(ROOT / 'round68/evaluate_candidate_v2.py'),
                        '--reference', str(reference), '--candidate', str(score), '--out', str(output)],
                       check=True, stdout=log, stderr=subprocess.STDOUT, cwd=ROOT)
    data = json.loads(output.read_text())
    results[name] = {k: data[k] for k in ['strict', 'actual_midi']}
    ref_summary, ref_events = analyze(reference)
    cand_summary, cand_events = analyze(score)
    def counter(events, fields, rests):
        return collections.Counter(tuple(e[k] for k in fields) for e in events if e['rest'] == rests)
    diagnostic = {}
    for label, fields, rests in [
        ('pitch_multiset_per_container', ['part', 'measure_index', 'staff', 'step', 'alter', 'octave'], False),
        ('rest_events_direct_index', ['part', 'measure_index', 'staff', 'onset', 'duration', 'type', 'actual_notes', 'normal_notes'], True),
    ]:
        expected, observed = counter(ref_events, fields, rests), counter(cand_events, fields, rests)
        diagnostic[label] = {'expected': sum(expected.values()), 'observed': sum(observed.values()),
                             'matches': sum((expected & observed).values()), 'full_equal': expected == observed}
    diagnostic.update(reference_structure=ref_summary, candidate_structure=cand_summary,
                      pitch_only_is_not_a_rhythm_accuracy_score=True,
                      voice_names_tie_spelling_and_engraving_not_certified=True)
    results[name]['independent_diagnostics'] = diagnostic
assert all(sha(r['path']) == r['sha256'] for r in seal['files'])
(CASE / 'first-whole-work-evaluation-summary.json').write_text(json.dumps(results, indent=2))
for name, data in results.items():
    print(name, json.dumps({'strict': data['strict'], 'midi': {k: data['actual_midi'][k]
          for k in ['status', 'expected', 'observed', 'matches', 'full_equal']}}, indent=2), flush=True)
