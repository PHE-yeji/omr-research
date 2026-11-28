"""Audit actual MIDI note-on/off events, including tie sustain, independently."""
import base64,collections,importlib.metadata,io,json,sys
from fractions import Fraction as F
from pathlib import Path
import mido,verovio
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round45'
def native(xml):
    kit=verovio.toolkit();kit.setOptions({'inputFrom':'musicxml'});assert kit.loadData(xml);raw=base64.b64decode(kit.renderToMIDI());midi=mido.MidiFile(file=io.BytesIO(raw));active=collections.defaultdict(list);events=[];tick=0
    for msg in mido.merge_tracks(midi.tracks):
        tick+=msg.time
        if msg.type=='note_on'and msg.velocity>0:active[msg.channel,msg.note].append(tick)
        elif msg.type=='note_off'or msg.type=='note_on'and msg.velocity==0:
            q=active[msg.channel,msg.note];assert q,'MIDI note-off without onset';start=q.pop(0);events.append((msg.note,F(start,midi.ticks_per_beat),F(tick-start,midi.ticks_per_beat)))
    assert not any(active.values()),'Open MIDI notes'
    return collections.Counter(events),raw,kit.renderToTimemap()
base='''<score-partwise version="4.0"><part-list><score-part id="P1"><part-name>Test</part-name></score-part></part-list><part id="P1"><measure number="1"><attributes><divisions>1</divisions><time><beats>2</beats><beat-type>4</beat-type></time><clef><sign>G</sign><line>2</line></clef></attributes><note id="a"><pitch><step>C</step><octave>4</octave></pitch><duration>1</duration>{start}<voice>1</voice><type>quarter</type>{nstart}</note><note id="b"><pitch><step>C</step><octave>4</octave></pitch><duration>1</duration>{stop}<voice>1</voice><type>quarter</type>{nstop}</note></measure></part></score-partwise>'''
controls={}
for name in ['plain','tie']:
    xml=base.format(start='<tie type="start"/>'if name=='tie'else'',stop='<tie type="stop"/>'if name=='tie'else'',nstart='<notations><tied type="start"/></notations>'if name=='tie'else'',nstop='<notations><tied type="stop"/></notations>'if name=='tie'else'');events,raw,times=native(xml);controls[name]=(events,times);(OUT/f'midi-control-{name}.mid').write_bytes(raw)
assert controls['plain'][1]==controls['tie'][1]and controls['plain'][0]!=controls['tie'][0]
reference=ROOT/'round34/unseen-new-work/evaluation-only-publisher.musicxml';candidate=OUT/'assembled-development.musicxml';expected,rm,rt=native(reference.read_text(encoding='utf-8'));actual,cm,ct=native(candidate.read_text(encoding='utf-8'));(OUT/'evaluation-reference.mid').write_bytes(rm);(OUT/'evaluation-candidate.mid').write_bytes(cm)
dump=lambda cc:[{'midi':pitch,'onset':str(onset),'duration':str(duration),'count':count}for(pitch,onset,duration),count in sorted(cc.items())]
result={'importer':verovio.toolkit().getVersion(),'mido':importlib.metadata.version('mido'),'minimal_tie_control':{'same_old_timemap':True,'different_actual_midi':True,'plain':dump(controls['plain'][0]),'tied':dump(controls['tie'][0])},'whole_actual_midi':{'expected':sum(expected.values()),'observed':sum(actual.values()),'matches':sum((expected&actual).values()),'full_equal':expected==actual,'missing':dump(expected-actual),'extra':dump(actual-expected)},'old_timemap_equality_is_not_sustain_certification':True,'candidate_not_modified':True,'reference_used_only_for_evaluation':True,'general_goal_complete':False};(OUT/'midi-audit.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
