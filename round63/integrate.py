import hashlib,json,shutil
from pathlib import Path
R=Path(__file__).resolve().parents[1];O=R/'round63';load=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
old=load(R/'round62/stack-final-frozen.json');assert len(old)==255 and all(sha(q['path'])==q['sha256']for q in old)
for name in ['hollow-controls-v7','partial-clock-controls-v1','export-controls-0-v1','export-controls-1-v1','source-controls-0-v1','source-controls-1-v1','tie-controls-v1']:assert load(O/name/'results.json')['all_passed'],name
for i in [0,1]:
 q=load(O/f'prior-regression-{i}-v1/results.json');assert q['completed']==q['total']and all(not r['proposals']and r['original_candidate_unchanged']for r in q['rows'])
assert load(O/'render-verification.json')['all_passed']
q=load(O/'development-evaluation-v6.json');assert(q['strict']['matches'],q['strict']['complete_bars'],q['actual_midi']['matches'],q['actual_midi']['old_matching_events_lost'])==(286,44,445,0)
names=['source_hollow_cluster_recovery.py','source_recovered_role_inventory.py','source_anchored_partial_clock.py','source_recovered_sign_exclusion.py','source_recovered_chord_clock.py','source_recovered_chord_export.py'];proto=[{'path':str(O/n),'sha256':sha(O/n)}for n in names];assert not(O/'prototype-frozen.json').exists();(O/'prototype-frozen.json').write_text(json.dumps(proto,indent=2))
snapshot=O/'before-integration';snapshot.mkdir(exist_ok=False)
for p in [R/'run_source_supported.py',R/'experimental/README.md',*sorted((R/'experimental').glob('*.py'))]:
 target=snapshot/p.relative_to(R);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target)
(snapshot/'stack255.json').write_text(json.dumps(old,indent=2))
for n in names:
 target=R/'experimental'/n;assert not target.exists();shutil.copy2(O/n,target)
p=R/'run_source_supported.py';s=p.read_text();anchor='from source_joint_staff_export import apply as joint_staff_apply\n';assert s.count(anchor)==1;s=s.replace(anchor,anchor+'from source_recovered_chord_clock import plan as recovered_chord_plan\nfrom source_recovered_chord_export import apply as recovered_chord_apply\n')
anchor="ap.add_argument('--no-document-volta',action='store_true');";assert s.count(anchor)==1;s=s.replace(anchor,anchor+"ap.add_argument('--no-recovered-chord',action='store_true');")
anchor="'source_document_volta_enabled':not a.no_document_volta,";assert s.count(anchor)==1;s=s.replace(anchor,anchor+"'source_recovered_chord_enabled':not a.no_recovered_chord,")
anchor='        row.update(page=page,candidate_sha256=sha(candidate));';assert s.count(anchor)==1;added="""        if not a.no_recovered_chord:
            plan=recovered_chord_plan(case/'source.png',case/'source.musicxml',case/'tokens.json',stage/'augmented-segmentation.json',stage/'beam-graph.json',candidate);(folder/'recovered-chord-plan.json').write_text(json.dumps(plan,indent=2));target=folder/'recovered-chord.musicxml';audit=recovered_chord_apply(plan,candidate,target);validator.assertValid(etree.parse(str(target)));(folder/'recovered-chord-audit.json').write_text(json.dumps(audit,indent=2));row.update(candidate_before_recovered_chord=str(candidate),candidate=str(target),source_recovered_chord_changes=audit['changes']);candidate=target
""";s=s.replace(anchor,added+anchor).replace("'joint_staff_changes':row.get('source_joint_staff_changes',[]),","'joint_staff_changes':row.get('source_joint_staff_changes',[]),'recovered_chord_changes':row.get('source_recovered_chord_changes',[]),");p.write_text(s)
files={Path(q['path'])for q in old}|{R/'experimental'/n for n in names};freeze=[{'path':str(p),'sha256':sha(p)}for p in sorted(files)];assert len(freeze)==261;(O/'stack-integrated-frozen.json').write_text(json.dumps(freeze,indent=2));print('integrated261')
