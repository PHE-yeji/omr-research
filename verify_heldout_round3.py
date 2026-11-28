"""Evaluate frozen new-work round against manual reading of accepted spans."""
import hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT/'scripts'),str(ROOT.parent/'optimal-omr/scripts')]
from score_mapping import read_notes
from xml_events import analyze
plan=json.loads((ROOT/'heldout-round3-plan.json').read_text())
assert all(hashlib.sha256(Path(e['path']).read_bytes()).hexdigest()==e['sha256'] for e in plan['frozen_before_inference'])
reference={9:[('E',0,7),('F',1,7),('E',0,7),('D',1,7),('C',2,7),('C',1,7),
              ('B',1,6),('B',0,6),('A',1,6),('G',2,6),('G',1,6),('F',2,6),('F',1,6),('E',1,6),('E',0,6),('D',1,6)],
           15:[('G',1,6),('D',1,7),('D',1,6)]*8}
(ROOT/'reference/heldout-round3-manual.json').write_text(json.dumps({'source':'Independent manual reading of actual Augener La Campanella source crops; five-sharp key, explicit naturals/double sharps on p9 and eight G#-D#-D# chords on p15.',
                                                                 'expected_changed_pitches':reference},indent=2))
rows=[]
for work in ['liszt','schumann']:
    manifest=json.loads((ROOT/'heldout-round3'/work/'manifest.json').read_text())
    assert len(manifest['pages'])==4
    for row in manifest['pages']:
        c=Path(row['directory']);before=read_notes(ET.parse(c/'source.musicxml').getroot());after=read_notes(ET.parse(c/'published.musicxml').getroot())
        assert len(before)==len(after)
        def pitch(n):return (n['step'],n['alter'],n['octave'])
        changed=[pitch(b) for a,b in zip(before,after) if pitch(a)!=pitch(b)]
        if work=='liszt' and row['page'] in reference:
            assert changed==reference[row['page']],(row['page'],changed)
        else:assert not changed
        _,a=analyze(c/'source.musicxml');_,b=analyze(c/'published.musicxml')
        for aa,bb in zip(a,b):
            diff={k for k in aa if aa[k]!=bb[k] and k!='accidental'}
            assert diff in [set(),{'octave'}]
        rows.append({'work':work,**row,'changed_pitches_source_checked':len(changed),
                     'non_octave_musical_fields_unchanged':True})
result={'pages':8,'works':3,'published_changes':sum(x['published_changes'] for x in rows),
        'source_checked_changes':sum(x['changed_pitches_source_checked'] for x in rows),
        'frozen_before_inference_and_unchanged':True,'whole_score_accuracy_verified':False,
        'unresolved_pages':sum(x['status']=='review_required' for x in rows),'pages_detail':rows,
        'cadenza_rhythm_repair_completed':False,'general_goal_complete':False}
assert result['source_checked_changes']==40
(ROOT/'heldout-round3/verification.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
