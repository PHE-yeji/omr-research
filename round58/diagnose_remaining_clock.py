"""Evaluation only: identify clock drift without modifying either score."""
import argparse, collections, hashlib, json, xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path
import verovio

def inspect(path):
    root = ET.parse(path).getroot()
    identities, clocks = {}, []
    for pi, part in enumerate(root.findall('part'), 1):
        division = 1
        for mi, measure in enumerate(part.findall('measure'), 1):
            cursor, previous, maximum = F(0), F(0), F(0)
            voices = collections.defaultdict(list)
            for j, child in enumerate(measure):
                if child.tag == 'attributes':
                    division = int(child.findtext('divisions', str(division)))
                elif child.tag in ('forward', 'backup'):
                    cursor += F(child.findtext('duration', '0')) / division * (-1 if child.tag == 'backup' else 1)
                    maximum = max(maximum, cursor)
                elif child.tag == 'note':
                    grace = child.find('grace') is not None
                    chord = child.find('chord') is not None
                    onset = previous if chord else cursor
                    duration = F(0) if grace else F(child.findtext('duration', '0')) / division
                    voices[child.findtext('voice', '1')].append({
                        'onset': str(onset), 'duration': str(duration),
                        'staff': child.findtext('staff', '1'), 'grace': grace,
                        'rest': child.find('rest') is not None,
                        'pitch': ''.join(child.findtext('pitch/' + s, '') for s in ('step', 'alter', 'octave')),
                    })
                    maximum = max(maximum, onset + duration)
                    if not chord:
                        previous = onset
                        cursor += duration
                    if child.find('pitch') is not None:
                        ident = f'clock-eval-{pi}-{mi}-{j}'
                        child.set('id', ident)
                        identities[ident] = (mi, grace)
            clocks.append({'part': pi, 'measure': mi, 'label': measure.get('number'),
                           'maximum_symbolic_extent': str(maximum), 'voices': dict(voices)})
    kit = verovio.toolkit()
    kit.setOptions({'inputFrom': 'musicxml'})
    assert kit.loadData(ET.tostring(root, encoding='unicode'))
    onsets = collections.defaultdict(list)
    for event in kit.renderToTimemap():
        for ident in event.get('on', []):
            if ident in identities and not identities[ident][1]:
                onsets[identities[ident][0]].append(event['qstamp'])
    return {'sha256': hashlib.sha256(path.read_bytes()).hexdigest(), 'clocks': clocks,
            'first_nongrace_playback_onsets': {str(k): min(v) for k, v in onsets.items()}}

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--reference', type=Path, required=True)
    ap.add_argument('--candidate', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    assert not a.out.exists()
    reference, candidate = inspect(a.reference), inspect(a.candidate)
    assert len(reference['clocks']) == len(candidate['clocks'])
    rows = []
    for r, c in zip(reference['clocks'], candidate['clocks']):
        assert (r['part'], r['measure']) == (c['part'], c['measure'])
        mi = str(r['measure'])
        rows.append({'measure': r['measure'], 'reference_extent': r['maximum_symbolic_extent'],
                     'candidate_extent': c['maximum_symbolic_extent'],
                     'extent_delta': str(F(c['maximum_symbolic_extent']) - F(r['maximum_symbolic_extent'])),
                     'first_nongrace_playback_delta': candidate['first_nongrace_playback_onsets'][mi] - reference['first_nongrace_playback_onsets'][mi]})
    result = {'reference': reference, 'candidate': candidate, 'rows': rows,
              'reference_evaluation_only': True, 'candidate_not_modified': True,
              'no_clock_correction_applied': True,
              'timemap_does_not_certify_actual_midi_tie_sustain': True}
    a.out.write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps(rows, indent=2))

if __name__ == '__main__':
    main()
