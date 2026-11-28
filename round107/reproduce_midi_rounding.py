"""Synthetic-only reproduction of two-tick short notes in Verovio triplet MIDI."""
import argparse
import base64
from collections import Counter
import io
import json
from pathlib import Path
from xml.etree import ElementTree as E

import mido
import verovio


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
    root=E.fromstring('<score-partwise version="4.0"><part-list><score-part id="P1"><part-name>Synthetic triplets</part-name></score-part></part-list><part id="P1"/></score-partwise>')
    for mi in range(8):
        measure=E.SubElement(root.find('part'),'measure',number=str(mi+1))
        if mi==0:
            attr=E.SubElement(measure,'attributes');E.SubElement(attr,'divisions').text='6'
            time=E.SubElement(attr,'time');E.SubElement(time,'beats').text='4';E.SubElement(time,'beat-type').text='4'
            clef=E.SubElement(attr,'clef');E.SubElement(clef,'sign').text='G';E.SubElement(clef,'line').text='2'
        for ni in range(24):
            note=E.SubElement(measure,'note');pitch=E.SubElement(note,'pitch')
            E.SubElement(pitch,'step').text='C';E.SubElement(pitch,'octave').text='4'
            E.SubElement(note,'duration').text='1';E.SubElement(note,'type').text='16th'
            tm=E.SubElement(note,'time-modification');E.SubElement(tm,'actual-notes').text='3';E.SubElement(tm,'normal-notes').text='2'
            E.SubElement(note,'stem').text='up'
            for beam in ['1','2']:E.SubElement(note,'beam',number=beam).text=['begin','continue','end'][ni%3]
            if ni%3!=1:E.SubElement(E.SubElement(note,'notations'),'tuplet',type='start'if ni%3==0 else'stop',number='1')
    xml=E.tostring(root,encoding='unicode');(a.out/'input.musicxml').write_text(xml,encoding='utf8')
    toolkit=verovio.toolkit();assert toolkit.loadData(xml)
    raw=base64.b64decode(toolkit.renderToMIDI());(a.out/'output.mid').write_bytes(raw)
    midi=mido.MidiFile(file=io.BytesIO(raw));durations=[]
    for track in midi.tracks:
        tick=0;active={}
        for event in track:
            tick+=event.time
            if event.type not in ['note_on','note_off']:continue
            key=(event.channel,event.note)
            if event.type=='note_on'and event.velocity:active.setdefault(key,[]).append(tick)
            elif active.get(key):durations.append(tick-active[key].pop(0))
        assert not any(active.values())
    assert len(durations)==192
    histogram=Counter(durations);expected=midi.ticks_per_beat/6
    result=dict(synthetic_only=True,input_notes=192,actual_notes=len(durations),ticks_per_beat=midi.ticks_per_beat,
                expected_duration_ticks=expected,actual_duration_histogram=dict(histogram),
                durations_beyond_one_tick=sum(c for k,c in histogram.items()if abs(k-expected)>1),
                verovio_version=toolkit.getVersion())
    (a.out/'result.json').write_text(json.dumps(result,indent=2),encoding='utf8');print(json.dumps(result))


if __name__=='__main__':main()
