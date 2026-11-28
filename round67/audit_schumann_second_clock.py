"""Compare untouched reference/candidate intended clocks with music21 too."""
import collections
import json
from fractions import Fraction as F
from pathlib import Path

import music21

R=Path(__file__).resolve().parents[1];O=R/'round67';paths={'reference':R/'round47/evaluation-only-publisher.musicxml','candidate':O/'cached-complete-schumann/candidate.musicxml'};data={};counters={}
for label,path in paths.items():
 score=music21.converter.parse(str(path),forceSource=True);measures=[]
 for m in score.parts[0].getElementsByClass(music21.stream.Measure):
  notes=[]
  for n in m.recurse().notes:
   for p in n.pitches:notes.append({'pitch':p.nameWithOctave,'offset':str(F(n.getOffsetInHierarchy(m)).limit_denominator(10080)),'duration':str(F(n.quarterLength).limit_denominator(10080)),'grace':n.duration.isGrace})
  measures.append({'number':m.number,'offset':str(F(m.offset).limit_denominator(10080)),'highest_time':str(F(m.highestTime).limit_denominator(10080)),'notes':notes})
 expanded=score.expandRepeats().stripTies(inPlace=False,matchByPitch=True);events=collections.Counter()
 for part in expanded.parts:
  for n in part.recurse().notes:
   start=F(n.getOffsetInHierarchy(part)).limit_denominator(10080);duration=F(n.quarterLength).limit_denominator(10080)
   for p in n.pitches:events[(int(p.midi),start,duration,n.duration.isGrace)]+=1
 counters[label]=events;data[label]={'measure_clocks':measures,'expanded_notes_after_existing_ties':sum(events.values())}
a,b=counters['reference'],counters['candidate'];dump=lambda c:[{'midi':p,'onset':str(t),'duration':str(d),'grace':grace,'count':n}for(p,t,d,grace),n in sorted(c.items(),key=lambda q:q[0][1])]
out={'parser':'music21','version':music21.__version__,'source_reference_and_candidate_unchanged':True,'raw_reference_not_sanitized':True,'reference_consumed_development_diagnosis_only':True,'intended_repeated_clock_events':{'expected':sum(a.values()),'observed':sum(b.values()),'matches':sum((a&b).values()),'missing':dump(a-b),'extra':dump(b-a)},'data':data,'does_not_replace_or_relabel_existing_verovio_midi_score':True}
(O/'schumann-second-clock-diagnosis.json').write_text(json.dumps(out,indent=2));print(json.dumps({'totals':{k:v for k,v in out['intended_repeated_clock_events'].items()if k not in ['missing','extra']},'measure9':{label:data[label]['measure_clocks'][8]for label in paths}},indent=2))
