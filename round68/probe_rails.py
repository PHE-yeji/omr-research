import json,sys
from pathlib import Path
import cv2
R=Path(__file__).resolve().parents[1];O=R/'round68';sys.path[:0]=[str(O),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_cluster_beams import recover
from beam_graph import detect
from beam_endpoints import recover_long_stems
from beam_groups import consolidate
from source_cadenza import build,export_candidate
load=lambda p:json.loads(Path(p).read_text());case=R/'round67/unseen-op48no1/first-inference/baseline/page-05';out=O/'page05-rail-rebuild-v3';out.mkdir(exist_ok=False);g=cv2.imread(str(case/'source.png'),0);seg=load(O/'page05-rebuild-v2/augmented-segmentation.json');raw=detect(case/'source.png',seg);raw=recover(g,raw,seg);(out/'raw-beam-graph.json').write_text(json.dumps(raw,indent=2));print('extra rails',json.dumps(raw['positive_cluster_rail_recovery']),flush=True);raw=recover_long_stems(case/'source.png',raw,seg);beams=consolidate(g,raw);(out/'beam-graph.json').write_text(json.dumps(beams,indent=2));graph=build(case/'source.png',case/'source.musicxml',case/'tokens.json',seg,beams,R/'accidental-cnn/experiment3/model.pt',True);(out/'source-events.json').write_text(json.dumps(graph,indent=2));audit=export_candidate(graph,out/'candidate.musicxml');(out/'export-audit.json').write_text(json.dumps(audit,indent=2));print('original export guard passed',flush=True)
