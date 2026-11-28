"""Compare complete affected piano measures against a source-only evaluation reference."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as E

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'round100'))
from evaluate import events

FIELDS=['pitch','onset','duration','staff','voice']
key=lambda n:tuple(n[k]for k in FIELDS)


def evaluate(candidate,reference):
    actual=events(E.parse(candidate).getroot().findall('part')[reference['part']-1]);rows=[]
    for number,local in zip(reference['source_global_measures'],reference['local_measures']):
        expected=reference['measures'][str(number)];found=actual[local-1]
        e,a=Counter(map(key,expected)),Counter(map(key,found))
        missing=list((e-a).elements());extra=list((a-e).elements())
        rows.append(dict(source_measure=number,local_measure=local,expected_events=len(expected),
            actual_events=len(found),exact_events=sum((e&a).values()),missing_or_wrong=missing,unexpected_or_wrong=extra,
            pitch_inventory_exact=Counter(n['pitch']for n in expected)==Counter(n['pitch']for n in found),
            full_pitch_onset_duration_staff_voice_exact=not missing and not extra))
    return dict(candidate=str(candidate),fields=FIELDS,measures=rows,
                full_piano_reference_scope='complete two measures, both staves and all voices',
                whole_score_accuracy_verified=False,reference_used_only_for_evaluation=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--candidate',type=Path,required=True)
    p.add_argument('--reference',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();assert not a.out.exists();result=evaluate(a.candidate,json.loads(a.reference.read_text(encoding='utf8')))
    a.out.write_text(json.dumps(result,indent=2),encoding='utf8')
    print(json.dumps(result,indent=2))
