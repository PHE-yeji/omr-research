"""Evaluation-only source-reference and actual MIDI checks for revised chord attacks."""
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

from timeline import score_rows

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'round104'),str(ROOT/'round105'),str(ROOT/'round100')]
from evaluate_midi import milliseconds
from evaluate_midi_pitches import midi_pitch
from evaluate import events


def inspect_controls(controls,values,notes,ticks_per_beat,collect_failures=False):
    """Keep ambiguous MIDI identities unresolved and retain the one-tick bound."""
    matched={};tolerance=F(1,ticks_per_beat)
    for c in controls:
        v=values[c['id']];pitch=midi_pitch(c['pitch']);assert v['pitch']==pitch
        found=[n for n in notes if n['pitch']==pitch and abs(n['time_ms']-v['time'])<=6]
        c['midi_match_unique']=len(found)==1
        c['midi_candidates']=[dict(track=n['track'],pitch=n['pitch'],start=str(n['start']),
                                  duration=str(n['duration']))for n in found]
        if len(found)==1:matched[c['id']]=found[0]
    for c in controls:
        n=matched.get(c['id']);anchor=matched.get(c['anchor_id'])
        c['duration_pass']=bool(n and abs(n['duration']-F(c['source_duration']))<=tolerance)
        expected=F(c['source_onset'])-F(c['anchor_source_onset'])
        c['relative_onset_pass']=bool(n and anchor and abs(n['start']-anchor['start']-expected)<=tolerance)
        if n:
            c.update(actual_midi_pitch=n['pitch'],actual_quarter_duration=str(n['duration']),
                     duration_error_ticks=str((n['duration']-F(c['source_duration']))*ticks_per_beat))
        if n and anchor:c['actual_relative_quarter_onset']=str(n['start']-anchor['start'])
    if not collect_failures:
        assert all(c['midi_match_unique']and c['duration_pass']and c['relative_onset_pass']for c in controls),controls


def check(candidate,reference,collect_failures=False):
    candidate=Path(candidate);audit=json.loads(candidate.with_name('audit.json').read_text(encoding='utf8'))
    root=E.parse(candidate).getroot();rows=score_rows(root);controls=[]
    measures=dict(zip(reference['local_measures'],reference['source_global_measures']))
    part_events=events(root.findall('part')[reference['part']-1])
    for p in audit['source_timing_plan']['proposals']:
        if p['part']!=reference['part']or p['measure']not in measures:continue
        source=reference['measures'][str(measures[p['measure']])];control_group=[]
        for attack in p['attacks']:
            for i in attack:
                n=part_events[p['measure']-1][i]
                matches=[e for e in source if all(e[k]==n[k]for k in ['pitch','onset','duration','staff','voice'])]
                assert len(matches)==1,(p['measure'],i,n,matches)
                ident=f'source-triplet-midi-{len(controls)}';rows[(p['part'],p['measure'])]['notes'][i]['node'].set('id',ident)
                record=dict(id=ident,measure=p['measure'],pitch=n['pitch'],source_onset=n['onset'],source_duration=n['duration'])
                controls.append(record);control_group.append(record)
        for c in control_group:c['anchor_id']=control_group[0]['id'];c['anchor_source_onset']=control_group[0]['source_onset']
    expected=sum(len(attack)for p in audit['source_timing_plan']['proposals']for attack in p['attacks'])
    if not expected or len(controls)!=expected:
        raise ValueError('Reference must cover every selected source group; empty evaluations are refused')
    toolkit=verovio.toolkit();assert toolkit.loadData(E.tostring(root,encoding='unicode'))
    midi=mido.MidiFile(file=io.BytesIO(base64.b64decode(toolkit.renderToMIDI())));notes=[]
    for ti,track in enumerate(midi.tracks):
        tick=0;active={}
        for e in track:
            tick+=e.time
            if e.type not in ['note_on','note_off']:continue
            key=(e.channel,e.note)
            if e.type=='note_on'and e.velocity:active.setdefault(key,[]).append(tick)
            elif active.get(key):
                start=active[key].pop(0);notes.append(dict(track=ti,pitch=e.note,start=F(start,midi.ticks_per_beat),
                    duration=F(tick-start,midi.ticks_per_beat),time_ms=milliseconds(midi,start)))
    values={c['id']:toolkit.getMIDIValuesForElement(c['id'])for c in controls}
    inspect_controls(controls,values,notes,midi.ticks_per_beat,collect_failures)
    passed=sum(c['midi_match_unique']and c['duration_pass']and c['relative_onset_pass']for c in controls)
    return dict(controls=controls,verified_source_and_actual_midi_notes=passed,
        source_and_written_fields_matched=len(controls),toolkit_element_pitches_matched=len(controls),
        unique_actual_midi_matches=sum(c['midi_match_unique']for c in controls),
        relative_onsets_within_one_tick=sum(c['relative_onset_pass']for c in controls),
        durations_within_one_tick=sum(c['duration_pass']for c in controls),
        diagnostic_collects_failures=collect_failures,all_selected_midi_fields_verified=passed==len(controls),
        source_reference_used_only_for_evaluation=True,diagnostic_copy_only_adds_ids=True,
        timing_tolerance_ticks=1,global_page_clock_verified=False,whole_piano_performance_verified=False)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--candidate',type=Path,required=True)
    p.add_argument('--reference',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--collect-failures',action='store_true',help='Write all outcomes; keep ambiguous notes and timing errors as failures')
    a=p.parse_args();assert not a.out.exists();result=check(a.candidate,json.loads(a.reference.read_text(encoding='utf8')),a.collect_failures)
    a.out.write_text(json.dumps(result,indent=2),encoding='utf8');print('source and actual MIDI notes verified',result['verified_source_and_actual_midi_notes'])
    if not result['all_selected_midi_fields_verified']:raise SystemExit(1)
