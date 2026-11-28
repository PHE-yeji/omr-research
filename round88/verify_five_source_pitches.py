"""Evaluate five visually read source pitches after inference is finished.

These are previously seen development controls. They are never imported by
the recognition path and do not certify complete rhythm or voice ownership.
"""
import base64
import copy
import io
import json
from pathlib import Path
from xml.etree import ElementTree as E

import mido
import verovio
from music21 import converter

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = {4: {151: ('E', -1, 3), 152: ('A', -1, 3)},
             6: {134: ('A', -1, 3), 173: ('B', -1, 3), 174: ('G', 0, 3)}}


def fields(note):
    return (note.findtext('pitch/step'), int(note.findtext('pitch/alter', '0')),
            int(note.findtext('pitch/octave')))


def main():
    out = ROOT / 'round88/five-source-pitches-v1'
    out.mkdir(exist_ok=False)
    result = []
    for page, refs in REFERENCE.items():
        fresh = ROOT / f'round88/fresh-jiewo-p{page}-v1'
        audit = json.loads((fresh / 'export/audit.json').read_text())
        original = E.parse(fresh / 'first-prediction/source.musicxml').getroot()
        current = E.parse(fresh / 'export/candidate.musicxml').getroot()
        before, after = original.findall('.//note'), current.findall('.//note')
        imported = converter.parse(str(fresh / 'export/candidate.musicxml'), forceSource=True)
        expected_notes = []
        for ordinal, expected in refs.items():
            note = after[ordinal]
            assert fields(note) == expected
            transfer = next(c for c in audit['pitch_transfers'] if c['ordinal'] == ordinal)
            proposal = next(p for p in audit['plan']['changes'] if p['symbol_index'] == transfer['source_symbol'])
            assert proposal['source_staff'] == 5
            assert proposal['new_diatonic_index'] == expected[2] * 7 + 'CDEFGAB'.index(expected[0])
            # Verify this pitch survives complete-file Music21 import on the
            # same part/staff/measure/voice. This is a pitch-presence control;
            # it deliberately makes no claim about the measure's timing.
            _, measure, staff, voice, _ = transfer['source_key']
            parts = [p for p in imported.parts if p.id == 'P5-Staff' + staff]
            assert len(parts) == 1
            imported_measure = parts[0].measure(measure)
            voices = [v for v in imported_measure.voices if str(v.id) == voice]
            container = voices[0] if voices else imported_measure
            target_midi = 12 * (expected[2] + 1) + {'C': 0, 'D': 2, 'E': 4, 'F': 5,
                            'G': 7, 'A': 9, 'B': 11}[expected[0]] + expected[1]
            assert any(int(p.midi) == target_midi for n in container.recurse().notes for p in n.pitches)
            expected_notes.append((note, target_midi))
            result.append({'page': page, 'ordinal': ordinal, 'before': fields(before[ordinal]),
                           'after': fields(note), 'source_expected_pitch': expected,
                           'full_file_import_pitch_present': True,
                           'source_symbol': transfer['source_symbol'],
                           'actual_head': proposal['head'], 'source_staff': proposal['source_staff']})
        # Copy just the selected notes to independent parts so actual MIDI
        # pitch can be checked without claiming the unresolved full clock.
        score = E.Element('score-partwise', version='4.0')
        plist = E.SubElement(score, 'part-list')
        for i, (node, expected_midi) in enumerate(expected_notes, 1):
            pid = 'P' + str(i)
            sp = E.SubElement(plist, 'score-part', id=pid)
            E.SubElement(sp, 'part-name').text = 'Source pitch ' + str(i)
            part = E.SubElement(score, 'part', id=pid)
            measure = E.SubElement(part, 'measure', number='1')
            attributes = E.SubElement(measure, 'attributes')
            # Durations are intentionally normalized in this pitch-only
            # diagnostic; the original candidate is never changed.
            E.SubElement(attributes, 'divisions').text = '1'
            clef = E.SubElement(attributes, 'clef')
            E.SubElement(clef, 'sign').text = 'F'
            E.SubElement(clef, 'line').text = '4'
            note = E.SubElement(measure, 'note')
            note.append(copy.deepcopy(node.find('pitch')))
            E.SubElement(note, 'duration').text = '1'
            E.SubElement(note, 'type').text = 'quarter'
        excerpt = out / f'p{page}-pitch-only.musicxml'
        E.ElementTree(score).write(excerpt, encoding='utf-8', xml_declaration=True)
        tk = verovio.toolkit()
        tk.setOptions({'inputFrom': 'musicxml'})
        assert tk.loadFile(str(excerpt))
        binary = base64.b64decode(tk.renderToMIDI())
        (out / f'p{page}-pitch-only.mid').write_bytes(binary)
        midi = mido.MidiFile(file=io.BytesIO(binary))
        observed = sorted(e.note for track in midi.tracks for e in track if e.type == 'note_on' and e.velocity)
        assert observed == sorted(pitch for _, pitch in expected_notes)
    report = {'source_notes': result, 'all_five_source_pitches_equal': True,
              'full_file_import_pitch_presence': True, 'pitch_only_actual_midi_equal': True,
              'not_a_rhythm_or_voice_ownership_accuracy_control': True,
              'previously_seen_nonblind_development_controls': True,
              'whole_score_accuracy_verified': False}
    (out / 'results.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps({k: v for k, v in report.items() if k != 'source_notes'}, indent=2))


if __name__ == '__main__':
    main()
