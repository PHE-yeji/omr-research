"""Evaluation-only: track corrected note identities through import into actual MIDI."""
import argparse
import base64
import io
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as E

import mido
import verovio

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'round103'))
from evaluate_results import load,identities
sys.path.insert(0,str(ROOT/'round104'))
from evaluate_midi import milliseconds


def midi_pitch(pitch):
    name=pitch[0];octave=int(pitch[-1]);alter=int(pitch[pitch.index('(')+1:pitch.index(')')])if '('in pitch else 0
    return (octave+1)*12+dict(C=0,D=2,E=4,F=5,G=7,A=9,B=11)[name]+alter


def check(candidate,changes):
    audit=load(candidate.with_name('audit.json'));owners=audit['combined_native_owners']
    root=E.parse(candidate).getroot();nodes=root.findall('.//note');assert len(nodes)==len(owners)
    controls=[]
    for i,change in enumerate(changes):
        matches=[n for n,o in zip(nodes,owners)if o.get('source_proof')and
                 [o['source_proof']['symbol_index'],o['source_proof']['source_staff']]==change['source']]
        assert len(matches)==1;ident=f'clef-pitch-control-{i}';matches[0].set('id',ident)
        controls.append(dict(id=ident,source=change['source'],expected_pitch=change['after_pitch']))
    toolkit=verovio.toolkit();assert toolkit.loadData(E.tostring(root,encoding='unicode'))
    midi=mido.MidiFile(file=io.BytesIO(base64.b64decode(toolkit.renderToMIDI())));attacks=[]
    for track_index,track in enumerate(midi.tracks):
        tick=0
        for event in track:
            tick+=event.time
            if event.type=='note_on'and event.velocity:
                attacks.append(dict(track=track_index,pitch=event.note,time_ms=milliseconds(midi,tick)))
    for control in controls:
        values=toolkit.getMIDIValuesForElement(control['id']);expected=midi_pitch(control['expected_pitch'])
        assert values['pitch']==expected,(control,values)
        found=[a for a in attacks if a['pitch']==expected and abs(a['time_ms']-values['time'])<=6]
        assert found,(control,values)
        control.update(imported_midi_pitch=values['pitch'],actual_midi_attack_present=True)
    return controls


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();assert not a.out.exists();records=[]
    for page in load(ROOT/'round105/pitch-evaluation-final-v1.json')['pages']:
        candidate=ROOT/f'round105/full-exports-v1/{page["work"]}/page-{page["page"]:02}/stage101/export/candidate.musicxml'
        controls=check(candidate,page['changes']);records.append(dict(work=page['work'],page=page['page'],controls=controls))
        print(page['work'],page['page'],'actual corrected MIDI pitches',len(controls),flush=True)
    a.out.write_text(json.dumps(dict(pages=records,diagnostic_copy_only_adds_note_ids=True,
                                    global_score_timing_verified=False,all_score_pitches_verified=False),indent=2),encoding='utf8')


if __name__=='__main__':main()
