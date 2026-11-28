"""Evaluation-only MIDI attack check using source references and same-toolkit MEI IDs."""
import base64
from fractions import Fraction as F
import io
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as E

import mido
import verovio

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'round100'))
from evaluate import events

NS = {'m': 'http://www.music-encoding.org/ns/mei'}
XMLID = '{http://www.w3.org/XML/1998/namespace}id'
load = lambda p: json.loads(Path(p).read_text(encoding='utf8'))


def milliseconds(midi, tick):
    tempo = 500000; total = 0.0; previous = 0; at = 0
    for event in midi.tracks[0]:
        at += event.time
        if at > tick: break
        total += mido.tick2second(at-previous, midi.ticks_per_beat, tempo)*1000
        previous = at
        if event.type == 'set_tempo': tempo = event.tempo
    return total + mido.tick2second(tick-previous, midi.ticks_per_beat, tempo)*1000


def check(candidate, page, reference, spans):
    toolkit = verovio.toolkit(); assert toolkit.loadFile(str(candidate))
    midi = mido.MidiFile(file=io.BytesIO(base64.b64decode(toolkit.renderToMIDI())))
    mei = E.fromstring(toolkit.getMEI()); tick = 0; attacks = []
    assert any(e.type == 'track_name' and e.name == 'Part 1' for e in midi.tracks[1])
    for event in midi.tracks[1]:
        tick += event.time
        if event.type == 'note_on' and event.velocity:
            attacks.append(dict(pitch=event.note, time_ms=milliseconds(midi, tick)))
    first, last = reference['page_measures'][page-1]; expected = []; errors = []; used = set(); repeated_stops = []
    stops = {(t['stop_measure'], t['stop_onset'], t['pitch']) for t in spans['ties']}
    actual_notes = events(E.parse(candidate).getroot().find('part'))
    for local, measure in enumerate(mei.findall('.//m:measure', NS)):
        source_number = first + local
        notes = measure.find('m:staff[@n="1"]', NS).findall('.//m:note', NS)
        written = [n for n in actual_notes[local] if n['pitch'] != 'R']
        assert len(notes) == len(written)
        for element, n in zip(notes, written):
            # Written pitch/onset/duration are independently compared elsewhere.
            # Here the source reference says which written notes should attack.
            key = (source_number, n['onset'], n['pitch'])
            values = toolkit.getMIDIValuesForElement(element.get(XMLID))
            if key in stops:
                if any(a['pitch'] == values['pitch'] and abs(a['time_ms']-values['time']) <= 6 for a in attacks):
                    repeated_stops.append(dict(measure=source_number, onset=n['onset'], pitch=n['pitch']))
                continue
            match = [i for i, a in enumerate(attacks) if i not in used and a['pitch'] == values['pitch']
                     and abs(a['time_ms'] - values['time']) <= 6]
            record = dict(measure=source_number, onset=n['onset'], pitch=n['pitch'])
            if len(match) != 1: errors.append(record)
            else: used.add(match[0])
            expected.append(record)
    return dict(page=page, expected_vocal_midi_attacks=len(expected), actual_vocal_midi_attacks=len(attacks),
                missing_or_ambiguous_attacks=errors, unexpected_attacks=len(attacks)-len(used),
                rearticulated_source_tie_stops=repeated_stops,
                source_tie_stop_not_rearticulated=not repeated_stops, global_score_timing_verified=False)
