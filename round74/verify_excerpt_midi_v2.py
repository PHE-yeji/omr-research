"""Playback check for the two complete ordinary cross-staff piano bars only."""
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

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/'optimal-omr/scripts'))
from xml_events import analyze

OUT=ROOT/'round74/piano-midi-v2';OUT.mkdir(exist_ok=False)
source=ROOT/'round74/combined-candidates-v2/jiewo/page-04/candidate.musicxml'
reference=json.loads((ROOT/'round74/piano-two-bar-reference-v1.json').read_text())
original=ET.parse(source).getroot();part=original.findall('part')[4]
state={}
for m in part.findall('measure')[:2]:
    for a in m.findall('attributes'):
        for n in a:state[(n.tag,n.get('number'))]=copy.deepcopy(n)
root=ET.Element('score-partwise',{'version':'4.0'});plist=ET.SubElement(root,'part-list')
sp=copy.deepcopy(original.find('part-list/score-part[@id="P5"]'));plist.append(sp)
targetpart=ET.SubElement(root,'part',part.attrib)
for index,m in enumerate(part.findall('measure')[2:4],1):
    m=copy.deepcopy(m);m.set('number',str(index));targetpart.append(m)
attrs=ET.Element('attributes')
order=['divisions','key','time','staves','part-symbol','instruments','clef','staff-details','transpose','for-part','directive','measure-style']
for _,n in sorted(state.items(),key=lambda kv:order.index(kv[0][0])):attrs.append(copy.deepcopy(n))
targetpart[0].insert(0,attrs)
excerpt=OUT/'source-excerpt.musicxml';ET.ElementTree(root).write(excerpt,encoding='utf-8',xml_declaration=True)
toolkit=verovio.toolkit();toolkit.setOptions({'inputFrom':'musicxml','pageWidth':2200,
    'pageHeight':1300,'scale':40,'adjustPageHeight':True,'header':'none','footer':'none'})
assert toolkit.loadFile(str(excerpt))
(OUT/'preview.svg').write_text(toolkit.renderToSVG(1),encoding='utf-8')
midi=base64.b64decode(toolkit.renderToMIDI());(OUT/'playback.mid').write_bytes(midi)
decoded=mido.MidiFile(file=io.BytesIO(midi));notes=[]
for track in decoded.tracks:
    clock=0;active={}
    for event in track:
        clock+=event.time
        if event.type=='note_on'and event.velocity:
            active.setdefault((event.channel,event.note),[]).append(clock)
        elif event.type=='note_off'or event.type=='note_on'and event.velocity==0:
            stack=active.get((event.channel,event.note),[])
            if stack:
                start=stack.pop(0);notes.append({'midi':event.note,'onset':str(F(start,decoded.ticks_per_beat)),
                    'duration':str(F(clock-start,decoded.ticks_per_beat))})
steps={'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}
expected=[{'midi':12*(r['octave']+1)+steps[r['step']]+r['alter'],
    'onset':str(F(r['onset'])+4*(r['measure_index']-3)),'duration':r['duration']}for r in reference['events']]
key=lambda e:(F(e['onset']),e['midi'],F(e['duration']))
literal_duration_match=sorted(notes,key=key)==sorted(expected,key=key)
# Generate a separate, independently transcribed reference score. Compare
# actual MIDI to actual MIDI, preserving Verovio's one-tick note-off policy.
refroot=ET.Element('score-partwise',version='4.0')
pl=ET.SubElement(refroot,'part-list');sp=ET.SubElement(pl,'score-part',id='R1')
ET.SubElement(sp,'part-name').text='Source reference piano'
rpart=ET.SubElement(refroot,'part',id='R1')
for mi in [3,4]:
 m=ET.SubElement(rpart,'measure',number=str(mi-2))
 if mi==3:
  a=ET.SubElement(m,'attributes');ET.SubElement(a,'divisions').text='2'
  keynode=ET.SubElement(a,'key');ET.SubElement(keynode,'fifths').text='-6'
  t=ET.SubElement(a,'time');ET.SubElement(t,'beats').text='4';ET.SubElement(t,'beat-type').text='4'
  ET.SubElement(a,'staves').text='2'
  for staff,sign,line in [('1','G','2'),('2','F','4')]:
   c=ET.SubElement(a,'clef',number=staff);ET.SubElement(c,'sign').text=sign;ET.SubElement(c,'line').text=line
 for e in reference['events']:
  if e['measure_index']!=mi:continue
  n=ET.SubElement(m,'note');p=ET.SubElement(n,'pitch')
  ET.SubElement(p,'step').text=e['step'];ET.SubElement(p,'alter').text=str(e['alter']);ET.SubElement(p,'octave').text=str(e['octave'])
  ET.SubElement(n,'duration').text='1';ET.SubElement(n,'voice').text='1'
  ET.SubElement(n,'type').text='eighth';ET.SubElement(n,'staff').text=e['staff']
refpath=OUT/'independent-source-reference.musicxml';ET.ElementTree(refroot).write(refpath,encoding='utf-8',xml_declaration=True)
rt=verovio.toolkit();rt.setOptions({'inputFrom':'musicxml'});assert rt.loadFile(str(refpath))
refmidi=base64.b64decode(rt.renderToMIDI());(OUT/'independent-source-reference.mid').write_bytes(refmidi)
refevents=[];rm=mido.MidiFile(file=io.BytesIO(refmidi))
for track in rm.tracks:
 clock=0;active={}
 for event in track:
  clock+=event.time
  if event.type=='note_on'and event.velocity:active.setdefault((event.channel,event.note),[]).append(clock)
  elif event.type=='note_off'or event.type=='note_on'and event.velocity==0:
   stack=active.get((event.channel,event.note),[])
   if stack:
    start=stack.pop(0);refevents.append({'midi':event.note,'onset':str(F(start,rm.ticks_per_beat)),
      'duration':str(F(clock-start,rm.ticks_per_beat))})
matches=sorted(notes,key=key)==sorted(refevents,key=key)
assert sorted((n['midi'],n['onset'])for n in notes)==sorted((n['midi'],n['onset'])for n in expected)

result={'candidate':str(source),'candidate_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
    'source_measure_indices':[3,4],'excerpt_context_inherited_from_actual_previous_bars':True,
    'expected_written_events':expected,'reference_actual_midi_events':refevents,'midi_events':notes,
    'literal_written_duration_equal':literal_duration_match,'default_note_off_gap_ticks':1,
    'midi_ticks_per_quarter':decoded.ticks_per_beat,
    'all16_sounding_pitch_onset_duration_equal_to_independent_reference_midi':matches,
    'whole_score_performance_verified':False,'free_cadenza_performance_not_tested':True}
(OUT/'results.json').write_text(json.dumps(result,indent=2))
print(json.dumps({'expected':len(expected),'observed':len(notes),'all16_sounding_pitch_onset_duration_equal':matches},indent=2))
assert matches
