import hashlib
import json
import shutil
from pathlib import Path

R=Path(__file__).resolve().parents[1];O=R/'round65';load=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
old=load(R/'round64/stack-final-frozen.json');assert len(old)==261 and all(sha(q['path'])==q['sha256']for q in old)
for name,count in [('domain-controls-v2',17),('pitch-export-controls-v2',15),('sign-source-controls-v1',5)]:
 q=load(O/name/'results.json');assert q['all_passed']and q['passed']==count
for i in [0,1]:
 q=load(O/f'prior-regression-{i}-v1/results.json');assert q['completed']==q['total']and all(not r['proposals']and r['original_candidate_unchanged']for r in q['rows'])
q=load(O/'development-evaluation-v3.json');assert(q['strict']['matches'],q['strict']['complete_bars'],q['actual_midi']['matches'])==(288,46,448)
assert load(O/'render-verification.json')['all_passed']
for page in [1,2]:assert(O/f'page{page}-development-v4.musicxml').read_bytes()==(O/f'page{page}-development-v3.musicxml').read_bytes()
names=['source_owned_hollow_cluster','source_owned_chord_inventory','source_owned_accidental_exclusion','source_owned_chord_pitch','source_owned_chord_export'];proto=[{'path':str(O/(n+'.py')),'sha256':sha(O/(n+'.py'))}for n in names]
assert not(O/'prototype-frozen.json').exists();(O/'prototype-frozen.json').write_text(json.dumps(proto,indent=2))
snapshot=O/'before-integration';snapshot.mkdir(exist_ok=False)
for p in [R/'run_source_supported.py',R/'experimental/README.md',*sorted((R/'experimental').glob('*.py'))]:
 t=snapshot/p.relative_to(R);t.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,t)
(snapshot/'stack261.json').write_text(json.dumps(old,indent=2))
for n in names:
 p=R/'experimental'/(n+'.py');assert not p.exists();shutil.copy2(O/(n+'.py'),p)
p=R/'run_source_supported.py';s=p.read_text();anchor='from source_recovered_chord_export import apply as recovered_chord_apply';assert s.count(anchor)==1;s=s.replace(anchor,anchor+'\nfrom source_owned_chord_pitch import plan as owned_chord_plan\nfrom source_owned_chord_export import apply as owned_chord_apply')
anchor="ap.add_argument('--no-pitch-preserving-reflow',action='store_true');";assert s.count(anchor)==1;s=s.replace(anchor,anchor+"ap.add_argument('--no-source-symbol-ownership',action='store_true');")
anchor="'source_pitch_preserving_reflow_enabled':not a.no_pitch_preserving_reflow,";assert s.count(anchor)==1;s=s.replace(anchor,anchor+"'source_symbol_ownership_enabled':not a.no_source_symbol_ownership,")
anchor="        row.update(page=page,candidate_sha256=sha(candidate));"
assert s.count(anchor)==1
block="""        if not a.no_source_symbol_ownership:
            plan=owned_chord_plan(case/'source.png',case/'source.musicxml',case/'tokens.json',stage/'augmented-segmentation.json',stage/'beam-graph.json',candidate);(folder/'symbol-owned-chord-plan.json').write_text(json.dumps(plan,indent=2));target=folder/'symbol-owned-chord.musicxml';audit=owned_chord_apply(plan,candidate,target);validator.assertValid(etree.parse(str(target)));(folder/'symbol-owned-chord-audit.json').write_text(json.dumps(audit,indent=2));row.update(candidate_before_symbol_owned_chord=str(candidate),candidate=str(target),source_symbol_owned_chord_changes=audit['changes']);candidate=target
"""
s=s.replace(anchor,block+anchor)
anchor="'recovered_chord_changes':row.get('source_recovered_chord_changes',[]),";assert s.count(anchor)==1;s=s.replace(anchor,anchor+"'symbol_owned_chord_changes':row.get('source_symbol_owned_chord_changes',[]),")
p.write_text(s)
freeze=[{'path':q['path'],'sha256':sha(q['path'])}for q in old]+[{'path':str(R/'experimental'/(n+'.py')),'sha256':sha(R/'experimental'/(n+'.py'))}for n in names];freeze.sort(key=lambda q:q['path']);assert len(freeze)==266
(O/'stack-integrated-frozen.json').write_text(json.dumps(freeze,indent=2));print('Integrated five source-owned modules;266 frozen inputs')
