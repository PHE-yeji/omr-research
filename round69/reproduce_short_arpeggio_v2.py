"""Minimal importer diagnosis: no source score or notation is changed."""
import base64,collections,io,json
from pathlib import Path
import mido,verovio
O=Path(__file__).resolve().parent/'short-arpeggio-importer-controls-v2';O.mkdir(exist_ok=False);rows=[]
def make(duration,type_,tuplet,arpeggio,order):
 notes=[]
 for i,(step,octave)in enumerate(order):
  chord='<chord/>'if i else'';arp='<arpeggiate/>'if arpeggio=='all'or arpeggio=='root'and i==0 else'';tm='<time-modification><actual-notes>3</actual-notes><normal-notes>2</normal-notes></time-modification>'if tuplet else''
  bracket='<tuplet type="start" number="1"/>'if tuplet and i==0 else''
  notes.append(f'<note id="n{i}">{chord}<pitch><step>{step}</step><octave>{octave}</octave></pitch><duration>{duration}</duration><voice>1</voice><type>{type_}</type>{tm}<notations>{arp}{bracket}</notations></note>')
 if tuplet:
  for j in range(2):
   stop='<tuplet type="stop" number="1"/>'if j==1 else''
   notes.append(f'<note id="tail{j}"><pitch><step>A</step><octave>4</octave></pitch><duration>2</duration><voice>1</voice><type>16th</type><time-modification><actual-notes>3</actual-notes><normal-notes>2</normal-notes></time-modification><notations>{stop}</notations></note>')
 return '<score-partwise version="4.0"><part-list><score-part id="P1"><part-name>Test</part-name></score-part></part-list><part id="P1"><measure number="1"><attributes><divisions>12</divisions><time><beats>1</beats><beat-type>4</beat-type></time><clef><sign>G</sign><line>2</line></clef></attributes>'+''.join(notes)+'</measure></part></score-partwise>'
orders={'model_order':[('G',4),('C',3),('G',3),('C',4)],'ascending':[('C',3),('G',3),('C',4),('G',4)]}
for name,order in orders.items():
 for duration,type_,tuplet in [(2,'16th',True),(3,'16th',False),(6,'eighth',False)]:
  for arp in ['none','root','all']:
   label=f'{name}-{duration}-{arp}';xml=make(duration,type_,tuplet,arp,order);(O/(label+'.musicxml')).write_text(xml);kit=verovio.toolkit();kit.setOptions({'inputFrom':'musicxml'});assert kit.loadData(xml);tm=kit.renderToTimemap();byid=collections.defaultdict(lambda:{'on':[],'off':[]})
   for row in tm:
    for kind in ['on','off']:
     for key in row.get(kind,[]):byid[key][kind].append(row['qstamp'])
   backwards=[{'id':k,'on':v['on'],'off':v['off']}for k,v in byid.items()if v['on']and v['off']and min(v['on'])>min(v['off'])];raw=base64.b64decode(kit.renderToMIDI());(O/(label+'.mid')).write_bytes(raw);m=mido.MidiFile(file=io.BytesIO(raw));active=collections.defaultdict(list);tick=0;orphan=[]
   for msg in mido.merge_tracks(m.tracks):
    tick+=msg.time
    if msg.type=='note_on'and msg.velocity>0:active[msg.channel,msg.note].append(tick)
    elif msg.type=='note_off'or msg.type=='note_on'and msg.velocity==0:
     if not active[msg.channel,msg.note]:orphan.append({'pitch':msg.note,'tick':tick})
     else:active[msg.channel,msg.note].pop(0)
   rows.append({'case':label,'chord_note_count':4,'total_note_count':6 if tuplet else 4,'quarter_duration':f'{duration}/12','arpeggio':arp,'backward_times':backwards,'orphan_note_offs':orphan,'open_note_count':sum(len(v)for v in active.values()),'verovio_version':kit.getVersion()});print(rows[-1],flush=True)
assert all(not r['backward_times']and not r['orphan_note_offs']for r in rows if r['arpeggio']=='none');assert any(r['backward_times']and r['orphan_note_offs']for r in rows if r['quarter_duration']=='2/12'and r['arpeggio']=='all');(O/'results.json').write_text(json.dumps({'rows':rows,'minimal_importer_failure_reproduced':True,'not_a_source_score_correction':True,'no_playback_accuracy_claim':True},indent=2))
