"""Evaluation-only complete clean exercises, including actual MIDI quarter timing."""
import argparse
import base64
from fractions import Fraction as F
import io
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as E

import mido
import verovio

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'round100'))
from evaluate import events,signature
sys.path.insert(0,str(ROOT/'round105'))
from evaluate_midi_pitches import midi_pitch


def evaluate(candidate,reference,meter):
    root=E.parse(candidate).getroot();actual=events(root.find('part'))
    written=[[signature(n)for n in m]for m in actual]
    expected=[[signature(n)for n in m]for m in reference]
    toolkit=verovio.toolkit();assert toolkit.loadFile(str(candidate))
    midi=mido.MidiFile(file=io.BytesIO(base64.b64decode(toolkit.renderToMIDI())))
    found=[];active={};unpaired=[]
    for track_index,track in enumerate(midi.tracks):
        tick=0
        for event in track:
            tick+=event.time
            if event.type not in ['note_on','note_off']:continue
            key=(track_index,event.channel,event.note)
            if event.type=='note_on'and event.velocity:
                if key in active:unpaired.append(dict(key=key,reason='overlapping_same_pitch_attack'))
                active[key]=tick
            elif key in active:
                start=active.pop(key)
                found.append((event.note,F(start,midi.ticks_per_beat),F(tick-start,midi.ticks_per_beat)))
    unpaired.extend(dict(key=k,reason='missing_note_off')for k in active)
    wanted=[(midi_pitch(n['pitch']),F(mi)*meter+F(n['onset']),F(n['duration']))
            for mi,measure in enumerate(reference)for n in measure]
    remaining=found[:];missing=[]
    for pitch,onset,duration in wanted:
        matches=[i for i,n in enumerate(remaining)if n[0]==pitch and abs(n[1]-onset)<=F(1,midi.ticks_per_beat)
                 and abs(n[2]-duration)<=F(1,midi.ticks_per_beat)]
        if len(matches)!=1:missing.append(tuple(map(str,(pitch,onset,duration))))
        else:remaining.pop(matches[0])
    return dict(candidate=str(candidate),expected_notes=len(wanted),actual_midi_notes=len(found),
        all_written_pitch_onset_duration_exact=written==expected,missing_or_wrong_midi=missing,
        unexpected_midi=[tuple(map(str,n))for n in remaining],unpaired_notes=unpaired,
        midi_note_on_and_duration_exact_within_one_tick=not missing and not remaining and not unpaired,
        source_reference_used_only_for_evaluation=True,expressive_performance_verified=False)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--exports',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True);a=p.parse_args();assert not a.out.exists()
    reference=json.loads((ROOT/'round106/evaluation-only/clean-exercises-source-v2.json').read_text())['works'];rows=[]
    for work,expected in reference.items():
        candidate=a.exports/work/'page-01/stage101/export/candidate.musicxml'
        result=evaluate(candidate,expected,F(3,2)if work.endswith('3-8')else F(2));rows.append(dict(work=work,**result))
        print(work,result,flush=True)
    a.out.write_text(json.dumps(rows,indent=2),encoding='utf8')
    if any(not r['all_written_pitch_onset_duration_exact']or not r['midi_note_on_and_duration_exact_within_one_tick']for r in rows):raise SystemExit(1)


if __name__=='__main__':main()
