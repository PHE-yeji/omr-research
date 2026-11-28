"""Page-complete intrinsic diagnostics; never an accuracy denominator."""
import argparse
import collections
import json
import re
import sys
import xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/'optimal-omr/scripts'))
from xml_events import analyze

def inspect(path):
    root = ET.parse(path).getroot()
    structure,events = analyze(path)
    bybar = collections.defaultdict(list)
    for e in events:
        bybar[(e['part'],e['measure_index'])].append(e)
    differences = []
    for pi,part in enumerate(root.findall('part'),1):
        expected = None
        for mi,measure in enumerate(part.findall('measure'),1):
            for time in measure.findall('attributes/time'):
                beats,unit = time.findtext('beats'),time.findtext('beat-type')
                if beats and unit and re.fullmatch(r'\d+(?:\+\d+)*',beats):
                    expected = Fraction(4*sum(map(int,beats.split('+'))),int(unit))
                else:
                    expected = None
            if expected is None:
                continue
            notes = bybar[(pi,mi)]
            end = max((Fraction(e['onset'])+Fraction(e['duration'])for e in notes
                       if not e['grace']),default=Fraction(0))
            if end!=expected:
                differences.append({'part':pi,'measure_index':mi,'measure_label':measure.get('number'),
                    'encoded_meter_quarters':str(expected),'encoded_extent_quarters':str(end),
                    'diagnostic_only':True,'source_rhythm_error_independently_verified':False})
    lyrics = [l for l in root.iter('lyric')]
    duplicates = []
    for i,note in enumerate(root.iter('note')):
        counts=collections.Counter(l.get('number','1')for l in note.findall('lyric'))
        duplicates.extend({'note_ordinal_with_rests':i,'verse':v}for v,c in counts.items()if c>1)
    return {'structure':structure,'meter_extent_diagnostics':differences,
            'lyric_nodes':len(lyrics),'duplicate_verse_nodes':duplicates,
            'lyric_extend_nodes':len(root.findall('.//lyric/extend')),
            'perfect_source_support_verified':False}

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--cohort',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True)
    a=ap.parse_args()
    a.out.mkdir(exist_ok=False)
    rows=[]
    for p in json.loads((a.cohort/'results.json').read_text())['pages']:
        row={'work':p['work'],'page':p['page'],**inspect(Path(p['candidate']))}
        rows.append(row)
    (a.out/'results.json').write_text(json.dumps({'pages':rows,'expected':28,
        'all_pages_audited':len(rows)==28,'diagnostics_not_accuracy':True},indent=2))
    print(json.dumps([{'work':r['work'],'page':r['page'],'parts':r['structure']['parts'],
                       'meter_extent_diagnostics':len(r['meter_extent_diagnostics']),
                       'lyrics':r['lyric_nodes']}for r in rows],indent=2))
