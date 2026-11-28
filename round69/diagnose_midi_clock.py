"""Trace actual imported MIDI times back to deterministic source-note IDs."""
import base64,collections,hashlib,io,json,sys,xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path
import mido,verovio
R=Path(__file__).resolve().parents[1];O=R/'round69/midi-clock-diagnosis-v1';O.mkdir(exist_ok=False);sys.path[:0]=[str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_temporal_notes import read
candidate=R/'round69/op48-complete-v1/candidate.musicxml';before=hashlib.sha256(candidate.read_bytes()).hexdigest();root=ET.parse(candidate).getroot();nn=read(root);notes={}
for i,n in enumerate(nn):
 identity=f'probe-note-{i}';n['node'].set('id',identity);notes[identity]={'ordinal':i,**{k:n[k]for k in ['measure','staff','voice','onset','duration','step','alter','octave','grace','chord']},'node_xml':ET.tostring(n['node'],encoding='unicode')}
kit=verovio.toolkit();kit.setOptions({'inputFrom':'musicxml'});assert kit.loadData(ET.tostring(root,encoding='unicode'));mei=kit.getMEI();(O/'imported.mei').write_text(mei,encoding='utf8');tm=kit.renderToTimemap();(O/'timemap.json').write_text(json.dumps(tm,indent=2));byid=collections.defaultdict(lambda:{'on':[],'off':[]})
for row in tm:
 for kind in ['on','off']:
  for identity in row.get(kind,[]):byid[identity][kind].append({'qstamp':str(row.get('qstamp')),'tstamp':row.get('tstamp')})
bad=[];neighbours=[]
for identity,times in byid.items():
 values=kit.getMIDIValuesForElement(identity)
 if times['on']and times['off']and min(Fraction(q['qstamp'])for q in times['off'])<min(Fraction(q['qstamp'])for q in times['on']):bad.append({'id':identity,'times':times,'midi_values':values,'source':notes.get(identity)})
 if values and values.get('pitch')==67 and any(180<float(q['qstamp'])<190 or 325<float(q['qstamp'])<332 for kind in ['on','off']for q in times[kind]):neighbours.append({'id':identity,'times':times,'midi_values':values,'source':notes.get(identity)})
mei_root=ET.fromstring(mei);extreme=[]
for el in mei_root.iter():
 if el.tag.split('}')[-1]=='note'and any('dur' in k and str(v).startswith('-')for k,v in el.attrib.items()):extreme.append(ET.tostring(el,encoding='unicode'))
record={'backward_note_times':bad,'G4_neighbours_of_pairing_anomaly':neighbours,'negative_MEI_note_durations':extreme,'original_candidate_sha256':before,'original_candidate_unchanged':hashlib.sha256(candidate.read_bytes()).hexdigest()==before,'interpretation_not_yet_repaired':True};(O/'results.json').write_text(json.dumps(record,indent=2));print(json.dumps(record,indent=2))
