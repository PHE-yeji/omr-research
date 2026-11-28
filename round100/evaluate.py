"""Compare immutable first-pass outputs with a separate vocal reference."""
import argparse
import difflib
import hashlib
import json
import sys
from fractions import Fraction as F
from pathlib import Path
from xml.etree import ElementTree as E

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'round100'
load = lambda p: json.loads(Path(p).read_text(encoding='utf-8'))

def events(part):
    division = F(1)
    result = []
    for measure in part.findall('measure'):
        cursor = F(0)
        onset = F(0)
        notes = []
        for child in measure:
            if child.tag == 'attributes' and child.find('divisions') is not None:
                division = F(child.findtext('divisions'))
            elif child.tag in ['forward', 'backup']:
                cursor += F(child.findtext('duration', '0')) / division * (1 if child.tag == 'forward' else -1)
            elif child.tag == 'note':
                if child.find('chord') is None:
                    onset = cursor
                duration = F(child.findtext('duration', '0')) / division
                pitch = child.findtext('pitch/step', 'R')
                alter = child.findtext('pitch/alter', '0')
                if alter != '0':
                    pitch += f'({alter})'
                pitch += child.findtext('pitch/octave', '')
                notes.append(dict(pitch=pitch, duration=str(duration), onset=str(onset),
                    lyric=''.join(t.text or '' for l in child.findall('lyric') for t in l.findall('text')),
                    voice=child.findtext('voice', '1'), staff=child.findtext('staff', '1'),
                    grace=child.find('grace') is not None,
                    ties=[t.get('type') for t in child.findall('tie')],
                    slurs=[dict(s.attrib) for s in child.findall('notations/slur')],
                    tuplets=[t.tag for t in child.findall('time-modification')]))
                if child.find('chord') is None:
                    cursor += duration
        result.append(notes)
    return result

def signature(note):
    return tuple(note[k] for k in ['pitch', 'duration', 'onset'])

def evaluate(page, reference):
    folder = BASE / 'first-pass-v1' / f'page-{page:02}' / 'export'
    candidate = folder / 'candidate.musicxml'
    if not candidate.is_file():
        return dict(page=page, ready=False)
    audit = load(folder / 'audit.json')
    root = E.parse(candidate).getroot()
    parts = root.findall('part')
    first, last = reference['page_measures'][page-1]
    actual = events(parts[0])
    measures = []
    for local, number in enumerate(range(first, last+1)):
        expected = reference['measures'][str(number)]
        found = actual[local] if local < len(actual) else []
        es = [signature(n) for n in expected]
        fs = [signature(n) for n in found]
        matched = set()
        for block in difflib.SequenceMatcher(None, es, fs, autojunk=False).get_matching_blocks():
            matched.update(range(block.a, block.a+block.size))
        lyric_errors = []
        for n in expected:
            at = [x for x in found if x['onset'] == n['onset']]
            if n['lyric'] and [x['lyric'] for x in at] != [n['lyric']]:
                lyric_errors.append(dict(onset=n['onset'], expected=n['lyric'], actual=[x['lyric'] for x in at]))
        measures.append(dict(source_measure=number, pitch_onset_duration_exact=es==fs,
            expected_pitched=sum(n['pitch']!='R' for n in expected),
            exact_pitched_events=sum(expected[i]['pitch']!='R' for i in matched),
            actual_pitched=sum(n['pitch']!='R' for n in found),
            lyric_binding_errors=lyric_errors,
            expected=expected, actual=found))
    expected_text = ''.join(n['lyric'] for m in range(first,last+1) for n in reference['measures'][str(m)])
    actual_text = ''.join(n['lyric'] for m in actual for n in m)
    clefs = []
    for p, part in enumerate(parts, 1):
        for m, measure in enumerate(part.findall('measure'), first):
            for clef in measure.findall('attributes/clef'):
                clefs.append(dict(part=p, source_measure=m, staff=clef.get('number', '1'),
                    sign=clef.findtext('sign'), line=clef.findtext('line'),
                    octave=clef.findtext('clef-octave-change')))
    return dict(page=page, ready=True, candidate=str(candidate),
        sha256=hashlib.sha256(candidate.read_bytes()).hexdigest(),
        hash_matches_export_audit=hashlib.sha256(candidate.read_bytes()).hexdigest()==audit['candidate_sha256'],
        schema_valid=audit['schema_valid'], import_succeeded=audit['import_succeeded'],
        missing_imported_clef_definitions=audit['missing_imported_clef_definitions'],
        parts=len(parts), measures_per_part=[len(p.findall('measure')) for p in parts],
        expected_measures=last-first+1, actual_measures=len(actual),
        vocal_exact_measures=sum(m['pitch_onset_duration_exact'] for m in measures),
        expected_vocal_pitched=sum(m['expected_pitched'] for m in measures),
        exact_vocal_pitched_events=sum(m['exact_pitched_events'] for m in measures),
        actual_vocal_pitched=sum(m['actual_pitched'] for m in measures),
        expected_lyrics=expected_text, actual_lyrics=actual_text,
        lyric_text_exact=expected_text==actual_text,
        lyric_binding_error_count=sum(len(m['lyric_binding_errors']) for m in measures),
        all_part_lyric_nodes=len(root.findall('.//lyric')),
        all_part_pitched_nodes=len(root.findall('.//pitch')),
        clefs=clefs,
        octave_shift_nodes=[dict(n.attrib) for n in root.findall('.//octave-shift')],
        measures=measures)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    args=parser.parse_args()
    assert not args.out.exists(), args.out
    ref=load(BASE/'evaluation-only/vocal-reference-v2.json')
    pages=[evaluate(i,ref) for i in range(1,7)]
    result=dict(reference='evaluation-only/vocal-reference-v2.json',
        evaluation_is_independent_from_inference=True, blind_evaluation=False,
        piano_notes_and_rhythm_fully_verified=False, lyric_melisma_fully_verified=False,
        whole_score_accuracy_verified=False,pages=pages)
    args.out.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    for page in pages:
        print(json.dumps({k:v for k,v in page.items() if k not in ['measures','clefs','octave_shift_nodes']},ensure_ascii=False))

if __name__=='__main__':
    main()
