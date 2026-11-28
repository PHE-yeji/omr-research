"""Independent source-read pitch references, never imported by inference."""
import hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT/'scripts'))
sys.path.insert(0,str(ROOT.parent/'optimal-omr/scripts'))
from score_mapping import read_notes,replay_identity
from xml_events import analyze

def pitch(n):return (n['step'],n['alter'],n['octave'])
references=[
 {'id':'polonaise-op44-p03','basis':'Manual reading of the real PDF p3: Db-major key, natural G and A, explicit 8va over ten octave attacks; the terminal hook follows Bb.',
  'groups':[('F',0,6,5),('G',0,6,5),('A',0,6,5),('B',-1,6,5),('C',0,7,6),
            ('D',-1,7,6),('F',0,6,5),('D',-1,7,6),('C',0,7,6),('B',-1,6,5)],
  'source_image':str(ROOT/'probe/op44-octave-source.png')},
 {'id':'nocturne-op9-3-p14','basis':'Manual reading of the closing four notes under the final explicit 8va: written F#5 B5 C#6 D6; last whole note is in the D6 space above the C6 ledger.',
  'pitches':[('F',1,6),('B',0,6),('C',1,7),('D',0,7)],
  'source_image':str(ROOT/'probe/noct3-accepted-1.png')}
]
refdir=ROOT/'reference';refdir.mkdir(exist_ok=True)
(refdir/'round3-manual.json').write_text(json.dumps(references,indent=2))
rows=json.loads((ROOT/'round3/results.json').read_text());checks=[]
for ref in references:
    row=next(x for x in rows if x['id']==ref['id'])
    original=read_notes(ET.parse(row['primary']).getroot())
    actual=read_notes(ET.parse(ROOT/'round3'/(ref['id']+'.published.musicxml')).getroot())
    changed=[pitch(b) for a,b in zip(original,actual) if pitch(a)!=pitch(b)]
    expected=ref.get('pitches')
    if expected is None:expected=[(step,alter,octave) for step,alter,upper,lower in ref['groups'] for octave in [upper,lower]]
    assert changed==list(map(tuple,expected)),(ref['id'],changed,expected)
    _,a=analyze(Path(row['primary']));_,b=analyze(ROOT/'round3'/(ref['id']+'.published.musicxml'))
    differences=[]
    for i,(before,after) in enumerate(zip(a,b)):
        delta={k for k in before if before[k]!=after[k] and k!='accidental'}
        assert delta in [set(),{'octave'}],(ref['id'],i,delta)
        if delta:differences.append(i)
    assert len(a)==len(b) and len(differences)==len(expected)
    checks.append({'id':ref['id'],'matched':len(changed),'total':len(expected),
                   'all_published_changes_source_checked':True,'non_octave_musical_fields_unchanged':True})
published=sum(x['published_modified'] for x in rows)
assert published==sum(x['total'] for x in checks)
controls=json.loads((ROOT/'controls-round3/results.json').read_text());assert len(controls)==18 and all(x['passed'] for x in controls)
replay=[]
for row in rows:
    c=Path(row['source']);root=ET.parse(row['primary']).getroot();notes=replay_identity(root,json.loads((c/'tokens.json').read_text()))
    assert notes is not None
    replay.append({'id':row['id'],'exact_event_replay':True,'source_identified_notes':len(notes)})
frozen=json.loads((ROOT/'round3/code-manifest.json').read_text())
assert all(hashlib.sha256(Path(x['path']).read_bytes()).hexdigest()==x['sha256'] for x in frozen)
result={'pages':len(rows),'candidate_changes':sum(x['candidate_modified'] for x in rows),
        'published_changes':published,'source_checked_published_changes':sum(x['matched'] for x in checks),
        'checks':checks,'controls_passed':18,'controls_total':18,
        'exact_replay':replay,'replay_notes':sum(x['source_identified_notes'] for x in replay),
        'frozen_code_unchanged':True,'independent_holdout':False,
        'general_omr_goal_complete':False,'cadenza_rhythm_repair_completed':False}
(ROOT/'round3/verification.json').write_text(json.dumps(result,indent=2))
print(json.dumps({k:v for k,v in result.items() if k!='exact_replay'},indent=2))
