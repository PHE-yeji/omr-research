"""Isolated source-only recovery; never mutate the first failed run."""
import hashlib
import json
import sys
from pathlib import Path

import cv2

R = Path(__file__).resolve().parents[1]
O = R / 'round68'
sys.path[:0] = [str(O), str(R/'experimental'), str(R/'rhythm'), str(R/'scripts')]
from source_filled_chord_clusters import augment
from beam_graph import detect
from beam_endpoints import recover_long_stems
from beam_groups import consolidate
from source_cadenza import build, export_candidate
from source_cluster_beams import recover as recover_cluster_rails

load = lambda p: json.loads(Path(p).read_text())
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
frozen = load(R/'round67/stack-integrated-frozen.json')
seal = load(R/'round67/unseen-op48no1/first-failed-run-seal.json')
assert len(frozen) == 273 and all(sha(q['path']) == q['sha256'] for q in frozen)
assert all(sha(q['path']) == q['sha256'] for q in seal['files'])
assert not list((R/'round67/unseen-op48no1').glob('evaluation-only*'))
case = R/'round67/unseen-op48no1/first-inference/baseline/page-05'
stage = R/'round67/unseen-op48no1/first-inference/page-05/page-05'
out = O/'page05-rebuild-v2'
out.mkdir(exist_ok=False)
gray = cv2.imread(str(case/'source.png'), 0)
seg = load(stage/'augmented-segmentation.json')
unit = load(stage/'beam-graph.json')['unit']
aug = augment(gray, seg, unit)
(out/'augmented-segmentation.json').write_text(json.dumps(aug, indent=2))
audit = aug['filled_chord_cluster_recovery']
print(json.dumps({'accepted': [{'head': q['original_head_id'], 'bodies': len(q['proof']['bodies'])} for q in audit['accepted']], 'rejected': audit['rejected'] }), flush=True)
raw = detect(case/'source.png', aug)
raw = recover_cluster_rails(gray, raw, aug)
(out/'raw-beam-graph.json').write_text(json.dumps(raw, indent=2))
print(json.dumps({'new_rails':raw['positive_cluster_rail_recovery']}),flush=True)
raw = recover_long_stems(case/'source.png', raw, aug)
beams = consolidate(case/'source.png', raw)
(out/'beam-graph.json').write_text(json.dumps(beams, indent=2))
graph = build(case/'source.png', case/'source.musicxml', case/'tokens.json', aug, beams, R/'accidental-cnn/experiment3/model.pt', True)
(out/'source-events.json').write_text(json.dumps(graph, indent=2))
print(json.dumps({'targets': graph['targets'], 'attacks': len(graph['attacks'])}), flush=True)
audit = export_candidate(graph, out/'candidate.musicxml')
(out/'export-audit.json').write_text(json.dumps(audit, indent=2))
assert all(sha(q['path']) == q['sha256'] for q in frozen)
assert all(sha(q['path']) == q['sha256'] for q in seal['files'])
print('export passed with original root guard intact', flush=True)
