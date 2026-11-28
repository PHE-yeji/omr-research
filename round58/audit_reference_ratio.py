"""Evaluation-only reference encoding audit; never consumed by inference."""
import ast, hashlib, json, xml.etree.ElementTree as ET
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'round58'
reference = ROOT / 'round47/evaluation-only-publisher.musicxml'
root = ET.parse(reference).getroot()
rows = []
for mi, m in enumerate(root.findall('part/measure'), 1):
    for n in m.findall('note'):
        t = n.find('time-modification')
        if t is not None:
            rows.append({'measure_position': mi, 'printed_bar_label': m.get('number'),
                         'pitch': [n.findtext('pitch/step'), n.findtext('pitch/octave')],
                         'written_type': n.findtext('type'),
                         'actual_notes': t.findtext('actual-notes'), 'normal_notes': t.findtext('normal-notes'),
                         'tuplet_notation_children': len(n.findall('notations/tuplet'))})
assert len(rows) == 1 and rows[0]['measure_position'] == 9
assert (rows[0]['actual_notes'], rows[0]['normal_notes']) == ('2', '1')
assert rows[0]['tuplet_notation_children'] == 0
tree = ast.parse((ROOT/'round45/audit_midi.py').read_text())
scope = {}
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom))
                             or isinstance(n, ast.FunctionDef) and n.name == 'native'], type_ignores=[]),
             'independent-midi', 'exec'), scope)
native = scope['native']
template = '''<score-partwise version="4.0"><part-list><score-part id="P1"><part-name>Probe</part-name></score-part></part-list><part id="P1"><measure number="1"><attributes><divisions>4</divisions><time><beats>4</beats><beat-type>4</beat-type></time><clef><sign>G</sign><line>2</line></clef></attributes><note><pitch><step>C</step><octave>5</octave></pitch><duration>{duration}</duration><voice>1</voice><type>half</type>{ratio}<stem>up</stem></note></measure></part></score-partwise>'''
plain, _, _ = native(template.format(duration=8, ratio=''))
compressed, _, _ = native(template.format(duration=4, ratio='<time-modification><actual-notes>2</actual-notes><normal-notes>1</normal-notes></time-modification>'))
dump = lambda cc: [{'midi': p, 'onset': str(t), 'duration': str(d), 'count': n} for (p,t,d),n in sorted(cc.items())]
assert plain == compressed and sum(plain.values()) == 1
assert all(p == 72 and t == 0 and 1 < d < 2 for p,t,d in plain)
result = {'reference_sha256': hashlib.sha256(reference.read_bytes()).hexdigest(),
          'reference_ratios': rows,
          'source_crop_visually_inspected': str(OUT/'remaining-clock-source-bar9.png'),
          'source_observation': 'Main C5 head is hollow with a stem; no corresponding printed tuplet ratio is visible in this crop.',
          'isolated_actual_midi_control': {'plain_half': dump(plain), 'reference_style_compressed_half': dump(compressed)},
          'isolated_renderer_ignores_this_unmarked_ratio_for_sounding_length': True,
          'encoded_reference_quarter_units': '1', 'ordinary_written_half_quarter_units': '2',
          'do_not_infer_actual_performance_duration_from_encoded_ratio_alone': True,
          'fixed_raw_reference_scores_not_changed': True, 'inference_not_changed': True,
          'reference_not_assumed_to_be_unique_visual_truth': True,
          'does_not_explain_other_pitch_grace_clock_tie_errors': True,
          'reference_or_candidate_not_corrected': True}
target = OUT/'reference-ratio-audit.json'
assert not target.exists()
target.write_text(json.dumps(result, indent=2), encoding='utf-8')
print(json.dumps(result, indent=2))
