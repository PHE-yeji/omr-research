"""Evaluation only: independent references and native source-identity deltas."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as E

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'round100'))
from evaluate import events, signature
sys.path.insert(0, str(ROOT / 'round9'))
from run_checks import schema
from lxml import etree

load = lambda p: json.loads(Path(p).read_text(encoding='utf8'))


def identities(candidate):
    root = E.parse(candidate).getroot(); audit = load(candidate.with_name('audit.json'))
    flattened = [n for part in root.findall('part') for measure in events(part) for n in measure]
    owners = audit['combined_native_owners']
    assert len(flattened) == len(owners)
    result = defaultdict(list)
    for owner, note in zip(owners, flattened):
        proof = owner.get('source_proof')
        if proof is None: continue
        key = (proof['symbol_index'], proof['source_staff'])
        result[key].append(dict(part=owner['part'], measure=owner['measure'], **note))
    return result


def source_delta(before, after):
    old, new = identities(before), identities(after)
    missing = [list(k) for k in old if k not in new]
    changes = [dict(source=list(k), before=old[k], after=new[k]) for k in old if k in new and old[k] != new[k]]
    return dict(missing_original_source_ids=missing, changed_original_source_ids=changes,
                original_source_ids=len(old), new_source_ids=[list(k) for k in new if k not in old])


def verify(candidate, validator):
    root = E.parse(candidate).getroot(); audit = load(candidate.with_name('audit.json'))
    assert hashlib.sha256(candidate.read_bytes()).hexdigest() == audit['candidate_sha256']
    assert validator.validate(etree.parse(str(candidate))), list(validator.error_log)
    mei = E.parse(candidate.with_name('imported.mei')).getroot()
    ns = {'m': 'http://www.music-encoding.org/ns/mei'}
    missing = [n.get('n') for n in mei.findall('.//m:staffDef', ns) if n.find('m:clef', ns) is None]
    assert not missing, missing
    return root, audit, mei


def vocal(candidate, page, reference, spans, validator):
    root, audit, mei = verify(candidate, validator)
    first, last = reference['page_measures'][page - 1]; actual = events(root.find('part'))
    assert len(actual) == last - first + 1
    failures = []; lyric_errors = []; actual_slurs = []; opened = {}; ties = []
    for i, number in enumerate(range(first, last + 1)):
        expected = reference['measures'][str(number)]
        if [signature(n) for n in expected] != [signature(n) for n in actual[i]]:
            failures.append(dict(measure=number, expected=expected, actual=actual[i]))
        for n in expected:
            if n['lyric'] and [a['lyric'] for a in actual[i] if a['onset'] == n['onset']] != [n['lyric']]:
                lyric_errors.append(dict(measure=number, onset=n['onset'], expected=n['lyric']))
        for n in actual[i]:
            key = dict(measure=number, onset=n['onset'], pitch=n['pitch'])
            for s in n['slurs']:
                ident = s.get('number', '1')
                if s['type'] == 'start': opened[ident] = key
                elif s['type'] == 'stop': actual_slurs.append(dict(start=opened.pop(ident, None), stop=key))
            ties.extend(dict(**key, type=t) for t in n['ties'])
    wanted = [dict(start=dict(measure=s['measure'], **s['start']), stop=dict(measure=s['measure'], **s['stop']))
              for s in spans['slurs'] if first <= s['measure'] <= last]
    canon = lambda v: json.dumps(v, sort_keys=True)
    words = ''.join(n['lyric'] for measure in actual for n in measure)
    expected_words = ''.join(n['lyric'] for number in range(first, last + 1) for n in reference['measures'][str(number)])
    ns = {'m': 'http://www.music-encoding.org/ns/mei'}
    imported_words = ''.join(''.join(s.itertext()) for st in mei.findall('.//m:staff[@n="1"]', ns)
                             for s in st.findall('.//m:syl', ns))
    return dict(page=page, pitch_onset_duration_failures=failures, lyric_binding_errors=lyric_errors,
                lyric_text_exact=words == expected_words, imported_lyric_text_exact=imported_words == expected_words,
                source_pitched_notes=sum(n['pitch'] != 'R' for number in range(first, last + 1) for n in reference['measures'][str(number)]),
                source_lyrics=len(expected_words), expected_slurs=len(wanted),
                matched_slurs=len(set(map(canon, wanted)) & set(map(canon, actual_slurs))),
                actual_ties=ties, vocal_false_dynamics=len(root.find('part').findall('.//dynamics')),
                schema_valid=True, actual_imported_clefs_present=True,
                candidate_sha256=audit['candidate_sha256'], whole_score_accuracy_verified=False)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--exports', required=True, type=Path)
    p.add_argument('--out', required=True, type=Path)
    a = p.parse_args(); assert not a.out.exists()
    ref = load(ROOT / 'round100/evaluation-only/vocal-reference-v2.json')
    spans = load(ROOT / 'round100/evaluation-only/vocal-spans-reference-v1.json')
    validator = schema(); pages = []
    for page in range(1, 7):
        candidate = a.exports / f'page-{page:02}/stage101/export/candidate.musicxml'
        result = vocal(candidate, page, ref, spans, validator)
        before = ROOT / f'round101/cohort38-v2/manjianghong-c/page-{page:02}/candidate.musicxml'
        result['native_source_delta'] = source_delta(before, candidate)
        pages.append(result)
        print(page, 'vocal errors', len(result['pitch_onset_duration_failures']), 'lyric errors', len(result['lyric_binding_errors']),
              'missing native IDs', len(result['native_source_delta']['missing_original_source_ids']), flush=True)
    result = dict(pages=pages, evaluation_only=True, reference_used_in_inference=False,
                  whole_score_accuracy_verified=False, general_goal_complete=False)
    a.out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf8')


if __name__ == '__main__':
    main()
