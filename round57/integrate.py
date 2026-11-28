import hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round57';load=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
old=load(ROOT/'round56/stack-final-frozen.json');assert len(old)==217 and all(sha(Path(r['path']))==r['sha256']for r in old)
for name in ['nonhead-controls-0-v2','nonhead-controls-1-v2','grace-controls','sign-controls-0-v2','sign-controls-1-v2','source-controls-0-v2','source-controls-1-v2','export-controls-0-v2','export-controls-1-v2']:
    assert load(OUT/name/'results.json')['all_passed']
assert load(OUT/'actual-head-controls.json')['all_passed']and load(OUT/'render-verification.json')['all_passed']
for i in [0,1]:
    r=load(OUT/f'prior-regression-{i}-v2/results.json');assert r['completed']==r['total']and all(not x['proposals']and x['original_candidate_unchanged']for x in r['rows'])
assert(OUT/'source_body_clock.py').read_bytes()==(OUT/'source_grace_chord_clock.py').read_bytes()
names=['source_nonhead_curve.py','source_body_inventory_v3.py','source_preserved_grace.py','source_structural_sign_exclusion.py','source_grace_chord_clock.py','source_grace_chord_export.py']
snapshot=OUT/'before-integration';snapshot.mkdir(exist_ok=False)
for p in [ROOT/'run_source_supported.py',ROOT/'experimental/README.md',*sorted((ROOT/'experimental').glob('*.py'))]:
    dst=snapshot/p.relative_to(ROOT);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dst)
(snapshot/'stack217.json').write_text(json.dumps(old,indent=2))
for name in names:
    dst=ROOT/'experimental'/name;assert not dst.exists();shutil.copy2(OUT/name,dst)
p=ROOT/'run_source_supported.py';s=p.read_text();anchor='from source_body_clock_export import apply as body_clock_apply\n';assert s.count(anchor)==1;s=s.replace(anchor,anchor+'from source_grace_chord_clock import plan as grace_chord_plan\nfrom source_grace_chord_export import apply as grace_chord_apply\n')
anchor="ap.add_argument('--no-body-clock',action='store_true');";assert s.count(anchor)==1;s=s.replace(anchor,anchor+"ap.add_argument('--no-grace-chord',action='store_true');")
anchor="'source_body_clock_enabled':not a.no_body_clock,";assert s.count(anchor)==1;s=s.replace(anchor,anchor+"'source_grace_chord_enabled':not a.no_grace_chord,")
anchor='        row.update(page=page,candidate_sha256=sha(candidate));';assert s.count(anchor)==1
added="""        if not a.no_grace_chord:
            plan=grace_chord_plan(case/'source.png',case/'source.musicxml',case/'tokens.json',stage/'augmented-segmentation.json',stage/'beam-graph.json',candidate);(folder/'grace-chord-plan.json').write_text(json.dumps(plan,indent=2));target=folder/'grace-chord.musicxml';audit=grace_chord_apply(plan,candidate,target);validator.assertValid(etree.parse(str(target)));(folder/'grace-chord-audit.json').write_text(json.dumps(audit,indent=2));row.update(candidate_before_grace_chord=str(candidate),candidate=str(target),source_grace_chord_changes=audit['changes']);candidate=target
"""
s=s.replace(anchor,added+anchor).replace("'body_clock_changes':row.get('source_body_clock_changes',[]),","'body_clock_changes':row.get('source_body_clock_changes',[]),'grace_chord_changes':row.get('source_grace_chord_changes',[]),");p.write_text(s)
files={Path(r['path'])for r in old}|{ROOT/'experimental'/n for n in names};frozen=[{'path':str(p),'sha256':sha(p)}for p in sorted(files)];assert len(frozen)==223
(OUT/'stack-integrated-frozen.json').write_text(json.dumps(frozen,indent=2));print(json.dumps({'new_modules':names,'frozen_entries':len(frozen)}))
