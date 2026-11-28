"""Observe the pinned writer's exact tie decisions without changing its output."""
import copy
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as E

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'round73'))
from copisteria_replay import reading
from copisteria import write

FIELDS = ['si', 'kind', 'step', 'octave', 'alter', 'typ', 'dots', 'voice', 'chord',
          'grace', 'dur', 'onset', 'onset_p', 'tie', 'tie_stop']


def record(e):
    return {k: str(getattr(e, k)) if k == 'dur' else copy.deepcopy(getattr(e, k)) for k in FIELDS}


def capture(case):
    case = Path(case)
    rd = reading(case); pairs_kept = []; events = []
    owning_ties, owning_attach = write._drawn_ties, write._attach

    def ties(rd, pairs):
        kept = owning_ties(rd, pairs)
        for i, (a, b, nxt) in enumerate(pairs):
            if i in kept and b is not None:
                pairs_kept.append(dict(start=record(a), stop=record(b), next=nxt))
        return kept

    def attach(rd, built, *args, **kwargs):
        for part in built:
            for measure in part:
                for staff in measure['staves']:
                    if staff is None:
                        continue
                    for seq in staff['voices'].values():
                        events.extend(record(e) for e in seq if e.kind == 'note' and not e.copied and e.si >= 0)
        return owning_attach(rd, built, *args, **kwargs)

    try:
        write._drawn_ties = ties; write._attach = attach
        result = write.write(rd)
    finally:
        write._drawn_ties = owning_ties; write._attach = owning_attach
    if E.tostring(E.fromstring(result)) != E.tostring(E.parse(case / 'source.musicxml').getroot()):
        raise ValueError('Input reading does not exactly replay its owning XML')
    return dict(kept_tie_pairs=pairs_kept, events=events, owning_tree_exact=True)
