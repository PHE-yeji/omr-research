"""Independently read continuation semantics using music21, not Verovio."""
import json
from pathlib import Path

import music21

R=Path(__file__).resolve().parents[1];O=R/'round67';paths={'before':R/'round66/assembled-development-v3/candidate.musicxml','after':O/'satie-verified-order-v1/candidate.musicxml'};rows={}
for name,path in paths.items():
 score=music21.converter.parse(str(path),forceSource=True);continuations=[]
 for part in score.parts:
  for m in part.getElementsByClass(music21.stream.Measure):
   for n in m.recurse().notes:
    if isinstance(n,music21.note.Note)and n.tie is not None:continuations.append({'measure':m.number,'offset':str(n.getOffsetInHierarchy(m)),'pitch':n.nameWithOctave,'tie':n.tie.type,'duration':str(n.quarterLength)})
 collapsed=score.stripTies(inPlace=False,matchByPitch=True);sustains=[]
 for part in collapsed.parts:
  for m in part.getElementsByClass(music21.stream.Measure):
   for n in m.recurse().notes:
    for note in n.notes if isinstance(n,music21.chord.Chord)else[n]:
     if note.quarterLength>=5:sustains.append({'measure':m.number,'offset':str(n.getOffsetInHierarchy(m)),'pitch':note.nameWithOctave,'duration':str(note.quarterLength)})
 rows[name]={'ties':continuations,'long_sustains':sustains}
assert rows['before']==rows['after'],'Existing tie semantics changed in the independent parser'
out={'all_passed':True,'existing_tie_semantics_unchanged':True,'importer':'music21','version':music21.__version__,'rows':rows,'reference_not_read':True,'does_not_certify_arbitrary_renderer_behavior':True}
(O/'second-importer-verification.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
