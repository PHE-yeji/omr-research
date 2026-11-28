"""Independent complete voice-bar source transcription, import and actual MIDI."""
import base64
import copy
import io
import json
import re
import sys
import xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path
import mido
import verovio
from music21 import converter
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/'optimal-omr/scripts'))
from xml_events import analyze
load=lambda p:json.loads(p.read_text(encoding='utf-8'))

def pitch_fields(text):
    if text=='rest':return ('rest','0','0')
    m=re.fullmatch(r'([A-G])([b#]?)(\d+)',text);assert m
    return m[1],str({'':0,'b':-1,'#':1}[m[2]]),m[3]
def expand(bar):
    return sorted([(on,dur,*pitch_fields(p))for on,dur,ps in bar['attacks']for p in ps],key=lambda e:(F(e[0]),e[2:]))
def midi_events(binary):
    midi=mido.MidiFile(file=io.BytesIO(binary));events=[]
    for track in midi.tracks:
        now=0;active={}
        for e in track:
            now+=e.time
            if e.type=='note_on'and e.velocity:active.setdefault((e.channel,e.note),[]).append(now)
            elif e.type=='note_off'or e.type=='note_on'and e.velocity==0:
                starts=active.get((e.channel,e.note),[])
                if starts:
                    begin=starts.pop(0);events.append((e.note,str(F(begin,midi.ticks_per_beat)),str(F(now-begin,midi.ticks_per_beat))))
    return sorted(events)
def shell(bar,divisions):
    root=ET.Element('score-partwise',version='4.0');pl=ET.SubElement(root,'part-list');sp=ET.SubElement(pl,'score-part',id='P1');ET.SubElement(sp,'part-name').text='Source voice excerpt'
    part=ET.SubElement(root,'part',id='P1');m=ET.SubElement(part,'measure',number='1');a=ET.SubElement(m,'attributes');ET.SubElement(a,'divisions').text=str(divisions)
    k=ET.SubElement(a,'key');ET.SubElement(k,'fifths').text=str(bar['fifths']);t=ET.SubElement(a,'time');ET.SubElement(t,'beats').text=str(bar['beats']);ET.SubElement(t,'beat-type').text=str(bar['beat_type'])
    c=ET.SubElement(a,'clef');ET.SubElement(c,'sign').text=bar['clef'][0];ET.SubElement(c,'line').text=str(bar['clef'][1]);return root,m

if __name__=='__main__':
    out=ROOT/'round86/source-bars-import-midi-v2';out.mkdir(exist_ok=False);records=[];cache={}
    references=[ROOT/'round79/complete-bar-source-reference-v1.json',ROOT/'round80/complete-bar-source-reference-v2.json',ROOT/'round81/complete-bar-source-reference-v1.json',ROOT/'round82/complete-bar-source-reference-v1.json',ROOT/'round86/complete-bar-source-reference-v1.json']
    for b in sum((load(p)['bars']for p in references),[]):
        folder=f"{b['work']}/page-{b['page']:02}";file=ROOT/'round86/final-candidates-v3'/folder/'candidate.musicxml'
        expected=expand(b);actual=[]
        for e in analyze(file)[1]:
            if(e['part'],e['measure_index'],e['voice'],e['staff'])!=(b['part'],b['measure'],b['voice'],b['staff']):continue
            actual.append((e['onset'],e['duration'],'rest'if e['rest']else e['step'],'0'if e['rest']else e['alter'],'0'if e['rest']else e['octave']))
        actual.sort(key=lambda e:(F(e[0]),e[2:]));assert actual==expected,(b['work'],b['page'],b['measure'],actual,expected)
        if file not in cache:cache[file]=converter.parse(str(file),forceSource=True)
        xml=ET.parse(file).getroot();part=xml.findall('part')[b['part']-1];identifier=part.get('id')
        candidates=[p for p in cache[file].parts if p.id==identifier+'-Staff'+b['staff']]
        if not candidates:candidates=[p for p in cache[file].parts if p.partName=='Part '+str(b['part'])]
        assert len(candidates)==1,[(p.id,p.partName)for p in cache[file].parts]
        measure=candidates[0].measure(b['measure']);imported=[]
        # Context search can reach a Voice on another staff. Use actual
        # descendant containers; a single-voice measure has no Voice object.
        containers=list(measure.voices)
        if containers:
            chosen=[v for v in containers if str(v.id)==b['voice']];assert len(chosen)==1
            imported_notes=list(chosen[0].recurse().notesAndRests)
        else:imported_notes=list(measure.recurse().notesAndRests)
        for n in imported_notes:
            pitches=[('rest','0','0')]if n.isRest else[(p.step,str(int(p.accidental.alter)if p.accidental else 0),str(p.octave))for p in n.pitches]
            imported.extend((str(F(n.getOffsetInHierarchy(measure))),str(F(n.duration.quarterLength)),*p)for p in pitches)
        imported.sort(key=lambda e:(F(e[0]),e[2:]));assert imported==expected,(b,imported,expected)
        divisions=1
        for m in part.findall('measure')[:b['measure']]:
            if m.findtext('attributes/divisions'):divisions=int(m.findtext('attributes/divisions'))
        sub=out/f"{b['work']}-{b['page']:02}-p{b['part']}-m{b['measure']}";sub.mkdir()
        xr,xm=shell(b,divisions);source_m=part.findall('measure')[b['measure']-1]
        for n in source_m.findall('note'):
            if n.findtext('voice','1')!=b['voice']or n.findtext('staff','1')!=b['staff']:continue
            copied=copy.deepcopy(n)
            for s in copied.findall('staff'):copied.remove(s)
            xm.append(copied)
        mr,mm=shell(b,4)
        for on,dur,ps in b['attacks']:
            for i,ptext in enumerate(ps):
                n=ET.SubElement(mm,'note')
                if i:ET.SubElement(n,'chord')
                step,alter,octave=pitch_fields(ptext)
                if step=='rest':ET.SubElement(n,'rest')
                else:
                    p=ET.SubElement(n,'pitch');ET.SubElement(p,'step').text=step
                    if int(alter):ET.SubElement(p,'alter').text=alter
                    ET.SubElement(p,'octave').text=octave
                d=F(dur)*4;assert d.denominator==1;ET.SubElement(n,'duration').text=str(d.numerator);ET.SubElement(n,'voice').text=b['voice']
                typ,dots={F(1,4):('16th',0),F(1,2):('eighth',0),F(3,4):('eighth',1),F(1):('quarter',0),F(4):('whole',0)}[F(dur)];ET.SubElement(n,'type').text=typ
                for _ in range(dots):ET.SubElement(n,'dot')
        midi=[]
        for name,root in [('actual-excerpt',xr),('independent-reference',mr)]:
            target=sub/(name+'.musicxml');ET.ElementTree(root).write(target,encoding='utf-8',xml_declaration=True)
            tk=verovio.toolkit();tk.setOptions({'inputFrom':'musicxml','breaks':'none','adjustPageHeight':True});assert tk.loadFile(str(target))
            binary=base64.b64decode(tk.renderToMIDI());target.with_suffix('.mid').write_bytes(binary);target.with_suffix('.svg').write_text(tk.renderToSVG(1),encoding='utf-8');midi.append(midi_events(binary))
        assert midi[0]==midi[1],(b,midi)
        row={k:b[k]for k in ['work','page','part','measure','voice','staff']};row.update(expected_events=len(expected),pitched_events=sum(e[2]!='rest'for e in expected),actual_xml_equal=True,full_file_music21_import_equal=True,actual_excerpt_midi_equal=True,excerpt_directory=str(sub))
        records.append(row);print(json.dumps(row),flush=True)
    result={'bars':records,'complete_voice_bars':len(records),'source_events':sum(r['expected_events']for r in records),'pitched_events':sum(r['pitched_events']for r in records),
        'all_xml_import_and_actual_midi_equal':True,'default_renderer_noteoff_gap_ticks':1,'other_voices_and_source_expressions_complete':False,'development_controls_not_whole_score_accuracy':True}
    (out/'results.json').write_text(json.dumps(result,indent=2))
