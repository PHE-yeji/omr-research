"""Independent source reading; this file is evaluation data, never inference."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
right_glyphs=(
 'natural none flat flat natural none flat natural natural flat natural none '
 'flat flat natural none flat flat natural flat sharp natural natural flat '
 'natural none flat flat natural flat flat natural natural flat natural none '
 'flat flat natural none flat flat none none sharp natural natural none').split()
left_glyphs=(
 'none none flat natural none flat natural natural flat flat natural none '
 'flat natural none flat flat natural none flat natural natural flat natural '
 'none flat flat natural none flat natural natural flat flat natural none '
 'flat natural none flat flat natural none flat natural natural flat flat').split()
right_pitches=(
 'E7 C7 Eb7 Cb7 D7 Bb6 Db7 A6 C7 Ab6 B6 G6 '
 'Bb6 Gb6 A6 F6 Ab6 Fb6 G6 Eb6 F#6 D6 F6 Db6 '
 'E6 C6 Eb6 Cb6 D6 Bb5 Db6 A5 C6 Ab5 B5 G5 '
 'Bb5 Gb5 A5 F5 Ab5 Fb5 G5 Eb5 F#5 D5 F5 D5').split()
left_pitches=(
 'G6 Bb6 Gb6 A6 F6 Ab6 E6 G6 Eb6 Gb6 D6 F6 '
 'Db6 E6 C6 Eb6 Cb6 D6 Bb5 Db6 A5 C6 Ab5 B5 '
 'G5 Bb5 Gb5 A5 F5 Ab5 E5 G5 Eb5 Gb5 D5 F5 '
 'Db5 E5 C5 Eb5 Cb5 D5 Bb4 Db5 A4 C5 Ab4 Cb5').split()
assert len(right_glyphs)==len(left_glyphs)==len(right_pitches)==len(left_pitches)==48
reference={'basis':'Manual enlarged reading of actual p5 second system, four 12-note crops per hand; explicit glyphs separately from carried alterations. References not loaded by inference.',
 'source_pdf':'reuse-validation/input/liszt-liebestraum3.pdf','pdf_page':5,'local_measure':4,
 'right':{'visible_glyphs':right_glyphs,'sounding_pitches':right_pitches,'octave_line_indices_inclusive':[0,37]},
 'left':{'visible_glyphs':left_glyphs,'sounding_pitches':left_pitches,'octave_line_indices_inclusive':[0,29]},
 'pitch_count':96,'attack_count_per_hand':48,
 'correction_of_prior_reference':{'RH5':'none, earlier flat was wrong','RH16':'flat, earlier natural was wrong','RH19':'flat, earlier none was wrong'},
 'source_identity_recheck':'Second manual pass marked every target head by original pixel coordinate and enlarged the glyph immediately before it: RH39 none, RH41 flat, LH25 flat, LH27 natural, LH28 none. This supersedes the preliminary block-number-only labels retained in round5/preliminary-reference.json.',
 'timing':'single beamed cue eighth attacks under editorial free-cadenza policy; no fixed performance duration',
 'independent_new_work':False}
(ROOT/'reference/liszt-p5-chromatic-manual.json').write_text(json.dumps(reference,indent=2))
print('Wrote 96 source-read pitches and 96 explicit glyph labels')
