"""Integrate the tested experimental joint source clock, preserving checkpoint60."""
import hashlib,json,shutil
from pathlib import Path
R=Path(__file__).resolve().parents[1];O=R/'round61';load=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
old=load(R/'round60/stack-final-frozen.json');assert len(old)==249 and all(sha(q['path'])==q['sha256']for q in old)
for name in ['projection-controls-v3','source-controls-0-v1','source-controls-1-v1','export-controls-0-v2','export-controls-1-v2']:
 assert load(O/name/'results.json')['all_passed'],name
for i in [0,1]:
 q=load(O/f'prior-regression-{i}-v1/results.json');assert q['completed']==q['total']and all(not r['proposals']and r['original_candidate_unchanged']for r in q['rows'])
assert load(O/'render-verification.json')['all_passed']and load(O/'importer-extent-audit.json')['all_passed']
assert load(O/'development-evaluation-v1.json')['strict']['matches']==389
names=['source_joint_clock_projection.py','source_joint_staff_clock.py','source_joint_staff_export.py']
proto=[{'path':str(O/n),'sha256':sha(O/n)}for n in names];assert not (O/'prototype-frozen.json').exists();(O/'prototype-frozen.json').write_text(json.dumps(proto,indent=2))
snapshot=O/'before-integration';snapshot.mkdir(exist_ok=False)
for path in [R/'run_source_supported.py',R/'experimental/README.md',*sorted((R/'experimental').glob('*.py'))]:
 target=snapshot/path.relative_to(R);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(path,target)
(snapshot/'stack249.json').write_text(json.dumps(old,indent=2))
for name in names:
 target=R/'experimental'/name;assert not target.exists();shutil.copy2(O/name,target)
path=R/'run_source_supported.py';s=path.read_text()
anchor='from source_ordinary_staff_export import apply as ordinary_staff_apply\n';assert s.count(anchor)==1;s=s.replace(anchor,anchor+'from source_joint_staff_clock import plan as joint_staff_plan\nfrom source_joint_staff_export import apply as joint_staff_apply\n')
anchor="ap.add_argument('--no-ordinary-staff-clock',action='store_true');";assert s.count(anchor)==1;s=s.replace(anchor,anchor+"ap.add_argument('--no-joint-staff-clock',action='store_true');")
anchor="'source_ordinary_staff_clock_enabled':not a.no_ordinary_staff_clock,";assert s.count(anchor)==1;s=s.replace(anchor,anchor+"'source_joint_staff_clock_enabled':not a.no_joint_staff_clock,")
anchor='        row.update(page=page,candidate_sha256=sha(candidate));';assert s.count(anchor)==1
added="""        if not a.no_joint_staff_clock:
            plan=joint_staff_plan(case/'source.png',case/'source.musicxml',case/'tokens.json',stage/'augmented-segmentation.json',stage/'beam-graph.json',candidate);(folder/'joint-staff-plan.json').write_text(json.dumps(plan,indent=2));target=folder/'joint-staff.musicxml';audit=joint_staff_apply(plan,candidate,target);validator.assertValid(etree.parse(str(target)));(folder/'joint-staff-audit.json').write_text(json.dumps(audit,indent=2));row.update(candidate_before_joint_staff_clock=str(candidate),candidate=str(target),source_joint_staff_changes=audit['changes']);candidate=target
"""
s=s.replace(anchor,added+anchor).replace("'ordinary_staff_changes':row.get('source_ordinary_staff_changes',[]),","'ordinary_staff_changes':row.get('source_ordinary_staff_changes',[]),'joint_staff_changes':row.get('source_joint_staff_changes',[]),");path.write_text(s)
files={Path(q['path'])for q in old}|{R/'experimental'/n for n in names};freeze=[{'path':str(p),'sha256':sha(p)}for p in sorted(files)];assert len(freeze)==252
(O/'stack-integrated-frozen.json').write_text(json.dumps(freeze,indent=2));print('integrated252',names)
