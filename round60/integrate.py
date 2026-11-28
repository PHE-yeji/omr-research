import hashlib,json,shutil,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round60';load=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
old=load(ROOT/'round59/stack-final-frozen.json');assert len(old)==235 and all(sha(r['path'])==r['sha256']for r in old)
proto=load(OUT/'prototype-frozen-v2.json');assert len(proto)==14 and all(sha(r['path'])==r['sha256']for r in proto)
for name in['ruler-controls-v1','attached-reader-controls-v2','structural-curve-controls-v1','sign-controls-v1','source-controls-0-v2','source-controls-1-v2','export-controls-0-v2','export-controls-1-v2']:
 assert load(OUT/name/'results.json')['all_passed']
for i in[0,1]:
 q=load(OUT/f'prior-regression-{i}-v1/results.json');assert q['completed']==q['total']and all(not r['proposals']and r['original_candidate_unchanged']for r in q['rows'])
assert load(OUT/'render-verification.json')['all_passed']
normal=lambda p:ET.tostring(ET.parse(p).getroot());assert all(normal(OUT/f'export-controls-{i}-v2/positive.musicxml')==normal(OUT/'page1-development-v1.musicxml')for i in[0,1])
snapshot=OUT/'before-integration';snapshot.mkdir(exist_ok=False)
for p in[ROOT/'run_source_supported.py',ROOT/'experimental/README.md',*sorted((ROOT/'experimental').glob('*.py'))]:
 target=snapshot/p.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target)
(snapshot/'stack235.json').write_text(json.dumps(old,indent=2))
names=[Path(r['path']).name for r in proto]
for name in names:
 target=ROOT/'experimental'/name;assert not target.exists();shutil.copy2(OUT/name,target)
p=ROOT/'run_source_supported.py';s=p.read_text();anchor='from source_dotted_note_export import apply as dotted_reflow_apply\n';assert s.count(anchor)==1;s=s.replace(anchor,anchor+'from source_ordinary_staff_clock import plan as ordinary_staff_plan\nfrom source_ordinary_staff_export import apply as ordinary_staff_apply\n')
anchor="ap.add_argument('--no-dotted-note-reflow',action='store_true');";assert s.count(anchor)==1;s=s.replace(anchor,anchor+"ap.add_argument('--no-ordinary-staff-clock',action='store_true');")
anchor="'source_dotted_note_reflow_enabled':not a.no_dotted_note_reflow,";assert s.count(anchor)==1;s=s.replace(anchor,anchor+"'source_ordinary_staff_clock_enabled':not a.no_ordinary_staff_clock,")
anchor='        row.update(page=page,candidate_sha256=sha(candidate));';assert s.count(anchor)==1;added="""        if not a.no_ordinary_staff_clock:
            plan=ordinary_staff_plan(case/'source.png',case/'source.musicxml',case/'tokens.json',stage/'augmented-segmentation.json',stage/'beam-graph.json',candidate);(folder/'ordinary-staff-plan.json').write_text(json.dumps(plan,indent=2));target=folder/'ordinary-staff.musicxml';audit=ordinary_staff_apply(plan,candidate,target);validator.assertValid(etree.parse(str(target)));(folder/'ordinary-staff-audit.json').write_text(json.dumps(audit,indent=2));row.update(candidate_before_ordinary_staff_clock=str(candidate),candidate=str(target),source_ordinary_staff_changes=audit['changes']);candidate=target
""";s=s.replace(anchor,added+anchor).replace("'dotted_note_reflow_changes':row.get('source_dotted_note_reflow_changes',[]),","'dotted_note_reflow_changes':row.get('source_dotted_note_reflow_changes',[]),'ordinary_staff_changes':row.get('source_ordinary_staff_changes',[]),");p.write_text(s)
files={Path(r['path'])for r in old}|{ROOT/'experimental'/name for name in names};freeze=[{'path':str(p),'sha256':sha(p)}for p in sorted(files)];assert len(freeze)==249;(OUT/'stack-integrated-frozen.json').write_text(json.dumps(freeze,indent=2));print('integrated249',names)
