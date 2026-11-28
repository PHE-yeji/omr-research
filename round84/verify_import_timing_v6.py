"""Verify all repaired source entries in actual full-file importers and MIDI."""
import base64
import io
import json
import sys
import warnings
import xml.etree.ElementTree as E
from fractions import Fraction as F
from pathlib import Path

import mido
import verovio
from music21 import converter

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'round73'),str(ROOT/'round73/copisteria-source/src')]
from source_staff_context import _timing

load=lambda p:json.loads(p.read_text(encoding='utf-8'))

def midi_first_part(data,name):
    midi=mido.MidiFile(file=io.BytesIO(data));onsets=[]
    tracks=[t for t in midi.tracks if any(e.type=='track_name'and e.name==name for e in t)]
    assert len(tracks)==1,('Part MIDI track is not unique',name)
    for track in tracks:
        at=0
        for event in track:
            at+=event.time
            if event.type=='note_on'and event.velocity:
                onsets.append(F(at,midi.ticks_per_beat))
    return min(onsets)if onsets else None

def main():
    records=[];missing_defs=[];ns={'m':'http://www.music-encoding.org/ns/mei'}
    out=ROOT/'round84/import-timing-v6';out.mkdir(exist_ok=False)
    for row in load(ROOT/'round84/final-candidates-v3/results.json')['pages']:
        folder=f'{row["work"]}/page-{row["page"]:02}'
        mei=E.parse(ROOT/'round84/final-render-v3'/folder/'after/imported.mei').getroot()
        missing_defs.extend(dict(work=row['work'],page=row['page'],staff=d.get('n'))for d in mei.findall('.//m:staffDef',ns)if d.find('m:clef',ns)is None)
        if not row['changes']:continue
        before=E.parse(row['source']).getroot();after=E.parse(row['candidate']).getroot();spans,_,_=_timing(before)
        with warnings.catch_warnings(record=True)as ws:
            warnings.simplefilter('always')
            sb=converter.parse(row['source'],forceSource=True);sa=converter.parse(row['candidate'],forceSource=True)
        for change in row['changes']:
            number=change['first_source_measure'];entry=number-1;part_id=change['part']
            name=after.find(f"part-list/score-part[@id='{part_id}']/part-name").text
            pb=[p for p in sb.parts if p.partName==name];pa=[p for p in sa.parts if p.partName==name]
            assert len(pa)==len(pb)==1
            bm=list(pb[0].getElementsByClass('Measure'));am=list(pa[0].getElementsByClass('Measure'))
            expected=sum((spans[i]for i in range(entry)),F(0))
            actual=F(am[entry].offset);old=F(bm[entry].offset)
            assert actual==expected,(folder,part_id,'entry offset',actual,expected)
            written_measures=[m.find("note")is not None for m in before.find(f"part[@id='{part_id}']").findall("measure")]
            before_events=[(n.pitch.nameWithOctave if n.isNote else str(n.pitches)if n.isChord else'rest',F(n.duration.quarterLength),F(n.getOffsetInHierarchy(m)))for i,m in enumerate(bm)if written_measures[i]for n in m.recurse().notesAndRests]
            after_events=[(n.pitch.nameWithOctave if n.isNote else str(n.pitches)if n.isChord else'rest',F(n.duration.quarterLength),F(n.getOffsetInHierarchy(m)))for i,m in enumerate(am)if written_measures[i]for n in m.recurse().notesAndRests]
            # Music21 synthesizes full-bar rests in note-free measures. Their
            # old default-4/4 duration is precisely the bug being corrected.
            # Compare existing written material, not these inferred silences.
            assert before_events==after_events,(folder,'imported note content changed')
            staff_number=sum(max([int(x.text)for x in p.findall('.//staves')]+[1])for p in after.findall('part')[:int(part_id[1:])-1])+1
            measures=mei.findall('.//m:measure',ns)
            assert all(m.find(f'm:staff[@n="{staff_number}"]',ns).get('visible')=='false'for m in measures[:entry])
            assert measures[entry].find(f'm:staff[@n="{staff_number}"]',ns).get('visible')=='true'
            # Named source/actual entry measure proves global timing; a MIDI
            # first note can come later within that measure (e.g. initial rest).
            first_pitched_measure=next((i for i,m in enumerate(am)if i>=entry and list(m.recurse().notes)),None)
            first_note=next(iter(am[first_pitched_measure].recurse().notes))
            first_expected=sum((spans[i]for i in range(first_pitched_measure)),F(0))+F(first_note.getOffsetInHierarchy(am[first_pitched_measure]))
            tk=verovio.toolkit();tk.setOptions({'inputFrom':'musicxml'})
            assert tk.loadFile(row['candidate']);binary=base64.b64decode(tk.renderToMIDI())
            # These source exports have no channel assignments. Verovio uses
            # channel 0 for multiple parts, but retains unique named tracks.
            first_midi=midi_first_part(binary,name)
            path=out/f'{row["work"]}-{row["page"]:02}-{part_id}.mid';path.write_bytes(binary)
            midi_equal=first_midi==first_expected
            r=dict(work=row['work'],page=row['page'],part=part_id,first_source_measure=number,
                   expected_entry_quarters=str(expected),before_music21_entry_quarters=str(old),
                   after_music21_entry_quarters=str(actual),verovio_midi_first_note_quarters=str(first_midi),
                   expected_first_note_quarters=str(first_expected),first_pitched_measure=first_pitched_measure+1,midi_entry_matches_xml_columns=midi_equal,
                   all_existing_imported_pitches_durations_and_local_onsets_equal=True,
                   source_absent_staff_hidden=True,source_entry_staff_visible=True,
                   midi=str(path),import_warnings=[str(w.message)for w in ws])
            records.append(r);print(json.dumps(r,ensure_ascii=False),flush=True)
    assert not missing_defs,missing_defs
    (out/'results.json').write_text(json.dumps(dict(entries=records,all28_imported_staff_defs_have_clefs=True,music21_entry_timing_verified=True,all_midi_entry_times_match=all(r['midi_entry_matches_xml_columns']for r in records)),indent=2),encoding='utf-8')

if __name__=='__main__':main()
