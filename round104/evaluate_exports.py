"""Evaluate written vocals, ties/slurs, lyric bindings, source retention and MIDI attacks."""
import argparse
import copy
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as E

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'round103'))
from evaluate_results import vocal, source_delta, load, schema
sys.path.insert(0, str(ROOT / 'round104'))
from evaluate_midi import check


def canonical(node):
    return (node.tag, tuple(sorted(node.attrib.items())), (node.text or '').strip(),
            tuple(canonical(c) for c in node))


def without_ties_slurs(root):
    root = copy.deepcopy(root)
    for note in root.findall('.//note'):
        for tie in list(note.findall('tie')): note.remove(tie)
        notations = note.find('notations')
        if notations is not None:
            for child in list(notations):
                if child.tag in ['slur', 'tied']: notations.remove(child)
            if not len(notations): note.remove(notations)
    return root


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--exports', required=True, type=Path)
    p.add_argument('--out', required=True, type=Path)
    a = p.parse_args(); assert not a.out.exists()
    reference = load(ROOT / 'round100/evaluation-only/vocal-reference-v2.json')
    spans = load(ROOT / 'round100/evaluation-only/vocal-spans-reference-v1.json')
    validator = schema(); records = []
    expected_ties = []
    for tie in spans['ties']:
        expected_ties.extend([dict(measure=tie['start_measure'], onset=tie['start_onset'], pitch=tie['pitch'], type='start'),
                              dict(measure=tie['stop_measure'], onset=tie['stop_onset'], pitch=tie['pitch'], type='stop')])
    for page in range(1, 7):
        candidate = a.exports / f'page-{page:02}/stage101/export/candidate.musicxml'
        result = vocal(candidate, page, reference, spans, validator)
        before = ROOT / f'round103/full-exports-v1/page-{page:02}/stage101/export/candidate.musicxml'
        delta = source_delta(before, candidate)
        assert not delta['missing_original_source_ids'] and not delta['new_source_ids']
        assert canonical(without_ties_slurs(E.parse(before).getroot())) == canonical(without_ties_slurs(E.parse(candidate).getroot()))
        for c in delta['changed_original_source_ids']:
            for old, new in zip(c['before'], c['after']):
                assert all(old[k] == new[k] for k in old if k not in ['ties', 'slurs'])
        first, last = reference['page_measures'][page-1]
        wanted_ties = [t for t in expected_ties if first <= t['measure'] <= last]
        assert result['actual_ties'] == wanted_ties
        assert not result['pitch_onset_duration_failures'] and not result['lyric_binding_errors']
        assert result['matched_slurs'] == result['expected_slurs']
        result.update(all_other_xml_exact=True, original_source_ids_retained=delta['original_source_ids'],
                      changed_source_ids=[c['source'] for c in delta['changed_original_source_ids']],
                      midi=check(candidate, page, reference, spans))
        assert not result['midi']['missing_or_ambiguous_attacks']
        assert result['midi']['unexpected_attacks'] == 0 and result['midi']['source_tie_stop_not_rearticulated']
        records.append(result)
        (a.out.with_suffix('.progress.json')).write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding='utf8')
        print(page, 'slurs', result['matched_slurs'], '/', result['expected_slurs'], 'midi', result['midi'], flush=True)
    a.out.write_text(json.dumps(dict(pages=records, whole_score_accuracy_verified=False,
        piano_all_notes_and_rhythm_verified=False, general_goal_complete=False), ensure_ascii=False, indent=2), encoding='utf8')


if __name__ == '__main__':
    main()
