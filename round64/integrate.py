import hashlib,json,shutil
from pathlib import Path
R=Path(__file__).resolve().parents[1];O=R/'round64';load=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
old=load(R/'round63/stack-final-frozen.json');assert len(old)==261 and all(sha(q['path'])==q['sha256']for q in old)
for name in ['controls-0-v4','controls-1-v3','pitch-guard-controls-v1']:assert load(O/name/'results.json')['all_passed'],name
for i in [0,1]:
 q=load(O/f'prior-regression-{i}-v1/results.json');assert q['completed']==q['total']and all(not r['proposals']and r['original_candidate_unchanged']for r in q['rows'])
assert load(O/'render-verification.json')['all_passed'];q=load(O/'development-evaluation-v1.json');assert(q['strict']['matches'],q['strict']['complete_bars'],q['actual_midi']['matches'])==(287,45,447)
names=['source_recovered_chord_clock.py','source_recovered_chord_export.py'];proto=[{'path':str(O/n),'sha256':sha(O/n)}for n in names];assert not(O/'prototype-frozen.json').exists();(O/'prototype-frozen.json').write_text(json.dumps(proto,indent=2))
snapshot=O/'before-integration';snapshot.mkdir(exist_ok=False)
for p in [R/'run_source_supported.py',R/'experimental/README.md',*sorted((R/'experimental').glob('*.py'))]:
 target=snapshot/p.relative_to(R);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target)
(snapshot/'stack261.json').write_text(json.dumps(old,indent=2))
for n in names:shutil.copy2(O/n,R/'experimental'/n)
p=R/'run_source_supported.py';s=p.read_text();anchor="ap.add_argument('--no-recovered-chord',action='store_true');";assert s.count(anchor)==1;s=s.replace(anchor,anchor+"ap.add_argument('--no-pitch-preserving-reflow',action='store_true');")
anchor="'source_recovered_chord_enabled':not a.no_recovered_chord,";assert s.count(anchor)==1;s=s.replace(anchor,anchor+"'source_pitch_preserving_reflow_enabled':not a.no_pitch_preserving_reflow,")
anchor="plan=recovered_chord_plan(case/'source.png',case/'source.musicxml',case/'tokens.json',stage/'augmented-segmentation.json',stage/'beam-graph.json',candidate);";assert s.count(anchor)==1;s=s.replace(anchor,anchor[:-2]+",permit_pitch_preserving_reflow=not a.no_pitch_preserving_reflow);");p.write_text(s)
freeze=[{'path':q['path'],'sha256':sha(q['path'])}for q in old];assert len(freeze)==261;(O/'stack-integrated-frozen.json').write_text(json.dumps(freeze,indent=2));print('updated261owninginputs')
