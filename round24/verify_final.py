"""Freeze verified production integration, keeping development and blind results distinct."""
import collections,hashlib,json,sys
from pathlib import Path
from lxml import etree
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round9'),str(ROOT/'scripts')]
from run_checks import schema
from xml_events import analyze
def load(path):return json.loads((ROOT/path).read_text(encoding='utf-8'))
candidate=ROOT/'round24/runner-page04/page-04/source.candidate.musicxml';schema().assertValid(etree.parse(str(candidate)))
assert candidate.read_bytes()==(ROOT/'round24/pitch-v1/candidate.musicxml').read_bytes()
manifest=load('round24/runner-page04/manifest.json')
for row in manifest['code']:assert hashlib.sha256(Path(row['path']).read_bytes()).hexdigest()==row['sha256'],row['path']
_,old=analyze(ROOT/'round23/runner-page04/page-04/source.candidate.musicxml');_,new=analyze(candidate)
neutral=lambda ee:collections.Counter(json.dumps({k:v for k,v in e.items()if k not in['step','alter','octave','accidental']},sort_keys=True)for e in ee)
assert neutral(old)==neutral(new)
audit=load('round24/runner-page04/page-04/source-beam-pitches-audit.json');assert len(audit['changes'])==4 and len(audit['not_applied'])==3
native=load('round24/native-production/results.json');assert native['totals']['actual_playback']['candidate']['exact_matches']==204 and native['totals']['actual_playback']['candidate']['complete_bars']==6
assert native['totals']['written_time_no_grace_control']['candidate']['exact_matches']==205
for i,n in [(2,28),(5,34),(6,23),(9,27)]:
    r=native['rows'][i]['actual_playback']['candidate'];assert r['timed_events_equal']and r['exact_pitch_time_duration_matches']==n
controls=load('round24/production-pitch-controls/results.json');empty=load('round24/production-empty-slot-controls/results.json');inv=load('round24/production-invariance/results.json');state=load('round24/production-candidate-state-control/results.json')
assert controls['all_passed']and empty['all_passed']and inv['all_passed']
prior=load('round24/prior-clock-controls/results.json');pinv=load('round24/prior-clock-invariance-final/results.json');assert prior['all_passed']and pinv['all_passed']
reuse=load('round24/production-reuse-verification.json');assert reuse['production_candidates_byte_equal_to_prototype']==33
files=sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py'))+[ROOT/'run_free_cadenza.py',ROOT/'accidental-cnn/glyph_reader.py',ROOT/'accidental-cnn/experiment3/model.pt']
frozen=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in files];(ROOT/'round24/production-frozen.json').write_text(json.dumps(frozen,indent=2))
strict=load('round24/runner-page04/page-evaluation.json')['local_field_comparisons'][1]
result={'date':'2026-11-12','round':24,'scope':'post-reference development; not a new unseen test','candidate':str(candidate),'candidate_sha256':hashlib.sha256(candidate.read_bytes()).hexdigest(),'production_frozen_files':len(frozen),'actual_pitch_edits':4,'proposals_already_resolved_not_applied':3,'timing_voice_and_note_counts_preserved':True,'whole_page_actual':native['totals']['actual_playback']['candidate'],'whole_page_written_control':native['totals']['written_time_no_grace_control']['candidate'],'strict_notation_fields':[strict['exact_pitch_staff_time_type_ratio_matches'],244],'observed_notes':strict['observed_notes'],'source_notes':244,'source54_complete':[28,28],'source61_complete':[27,27],'source57_complete':[34,34],'source58_complete':[23,23],'source59_clock':[35,35],'source59_pitch_clock':[31,35],'unresolved_octave_notes':4,'source_pixel_controls':[controls['passed'],controls['total']],'empty_sign_slot_controls':[empty['passed'],empty['total']],'invariance_controls_pass':True,'prior_candidate_accidental_state_control':state,'prior_clock_controls':[prior['passed'],prior['total']],'prior_clock_invariance_pass':True,'reuse':reuse,'old33_unchanged_pages':31,'old33_source_reviewed_pitch_corrections':2,'whole_page_pass':False,'general_goal_complete':False,'inference_reads_reference':False,'new_option':'--source-beam-pitches','free_cadenza_fixed_duration_claimed':False}
(ROOT/'round24/final-verification.json').write_text(json.dumps(result,indent=2))
print(json.dumps({k:v for k,v in result.items()if k not in['prior_candidate_accidental_state_control','reuse']},indent=2))
