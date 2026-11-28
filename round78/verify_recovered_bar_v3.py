"""Independent full-file import plus actual excerpt MIDI against source reference."""
import base64
import copy
import hashlib
import io
import json
import sys
import xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path
import mido
import verovio
from music21 import converter

ROOT=Path(__file__).resolve().parents[1];ROUND=ROOT/'round78'
sys.path.insert(0,str(ROOT.parent/'optimal-omr/scripts'))
from xml_events import analyze
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def midi_notes(binary):
    decoded=mido.MidiFile(file=io.BytesIO(binary));result=[]
    for track in decoded.tracks:
        clock=0;active={}
        for e in track:
            clock+=e.time
            if e.type=='note_on'and e.velocity:active.setdefault((e.channel,e.note),[]).append(clock)
            elif e.type=='note_off'or e.type=='note_on'and e.velocity==0:
                q=active.get((e.channel,e.note),[])
                if q:
                    start=q.pop(0);result.append((e.note,str(F(start,decoded.ticks_per_beat)),str(F(clock-start,decoded.ticks_per_beat))))
    return sorted(result),decoded.ticks_per_beat

if __name__=='__main__':
    out=ROUND/'recovered-bass-import-midi-v3';out.mkdir(exist_ok=False)
    reference=load(ROUND/'recovered-bass-bar-reference-v1.json')
    source=ROUND/'final-candidates-v3/jiewo/page-06/candidate.musicxml'
    fields=['step','alter','octave','onset','duration']
    expected=[tuple(str(r[k])for k in fields)for r in reference['events']]
    actual=[tuple(str(e[k])for k in fields)for e in analyze(source)[1]if e['part']==4 and e['measure_index']==1 and not e['rest']]
    assert actual==expected
    music=converter.parse(str(source),forceSource=True);part=next(p for p in music.parts if p.partName=='Part 4')
    imported=[]
    for n in part.measure(1).recurse().notes:
        for p in n.pitches:
            imported.append((p.step,str(int(p.accidental.alter)if p.accidental else 0),str(p.octave),
                str(F(n.getOffsetInHierarchy(part.measure(1)))),str(F(n.duration.quarterLength))))
    assert imported==expected,(imported,expected)
    root=ET.parse(source).getroot();ex=ET.Element('score-partwise',version='4.0');plist=ET.SubElement(ex,'part-list')
    sp=ET.SubElement(plist,'score-part',id='P4');ET.SubElement(sp,'part-name').text='Source bass excerpt'
    p=ET.SubElement(ex,'part',id='P4');p.append(copy.deepcopy(root.findall('part')[3].findall('measure')[0]))
    excerpt=out/'candidate-excerpt.musicxml';ET.ElementTree(ex).write(excerpt,encoding='utf-8',xml_declaration=True)
    manual=ET.Element('score-partwise',version='4.0');manual.append(copy.deepcopy(plist));p=ET.SubElement(manual,'part',id='P4');m=ET.SubElement(p,'measure',number='1')
    attr=ET.SubElement(m,'attributes');ET.SubElement(attr,'divisions').text='1';key=ET.SubElement(attr,'key');ET.SubElement(key,'fifths').text='-6'
    time=ET.SubElement(attr,'time');ET.SubElement(time,'beats').text='4';ET.SubElement(time,'beat-type').text='4';c=ET.SubElement(attr,'clef');ET.SubElement(c,'sign').text='F';ET.SubElement(c,'line').text='4'
    for e in reference['events']:
        n=ET.SubElement(m,'note');p=ET.SubElement(n,'pitch')
        for k in ['step','alter','octave']:ET.SubElement(p,k).text=str(e[k])
        ET.SubElement(n,'duration').text='1';ET.SubElement(n,'voice').text='2';ET.SubElement(n,'type').text='quarter'
    ref=out/'independent-source-excerpt.musicxml';ET.ElementTree(manual).write(ref,encoding='utf-8',xml_declaration=True)
    results=[]
    for file in [excerpt,ref]:
        tk=verovio.toolkit();tk.setOptions({'inputFrom':'musicxml'});assert tk.loadFile(str(file))
        binary=base64.b64decode(tk.renderToMIDI());file.with_suffix('.mid').write_bytes(binary);file.with_suffix('.svg').write_text(tk.renderToSVG(1),encoding='utf-8')
        notes,tpq=midi_notes(binary);results.append({'file':str(file),'events':notes,'ticks_per_quarter':tpq})
    assert results[0]['events']==results[1]['events']and len(results[0]['events'])==4
    result={'candidate':str(source),'candidate_sha256':sha(source),'source_bar_matches':4,'source_bar_expected':4,
        'music21_actual_full_file_import_equal':True,'actual_candidate_midi_equals_independent_reference':True,
        'midi':results,'default_renderer_noteoff_gap_ticks':1,'full_source_performance_verified':False,
        'source_4_of4_development_control_not_full_score_accuracy':True}
    (out/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k!='midi'},indent=2))
