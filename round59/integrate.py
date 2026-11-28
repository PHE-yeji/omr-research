import hashlib,json,shutil,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round59';load=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
old=load(ROOT/'round58/stack-final-frozen.json');assert len(old)==231 and all(sha(r['path'])==r['sha256']for r in old)
prototype=load(OUT/'prototype-frozen-v2.json');assert len(prototype)==4 and all(sha(r['path'])==r['sha256']for r in prototype)
for name in ['dot-quarter-controls-v5','generic-dot-controls-v2','reflow-controls-0-v4','reflow-controls-1-v4']:
    assert load(OUT/name/'results.json')['all_passed']
assert load(OUT/'render-verification.json')['all_passed']
for i in [0,1]:
    r=load(OUT/f'prior-regression-{i}-v2/results.json');assert r['completed']==r['total']and all(not q['proposals']and q['original_candidate_unchanged']for q in r['rows'])
normal=lambda p:ET.tostring(ET.parse(p).getroot())
assert all(normal(OUT/f'reflow-controls-{i}-v4/positive.musicxml')==normal(OUT/'page2-development-v2.musicxml')for i in [0,1])
assert load(OUT/'cache-scope-equivalence.json')['all_passed']
snapshot=OUT/'before-integration';snapshot.mkdir(exist_ok=False)
for p in [ROOT/'run_source_supported.py',ROOT/'experimental/README.md',*sorted((ROOT/'experimental').glob('*.py'))]:
    target=snapshot/p.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target)
(snapshot/'stack231.json').write_text(json.dumps(old,indent=2))
names=[Path(r['path']).name for r in prototype]
for name in names:
    target=ROOT/'experimental'/name;assert not target.exists();shutil.copy2(OUT/name,target)
p=ROOT/'run_source_supported.py';s=p.read_text();anchor='from source_multirole_export import apply as multirole_apply\n';assert s.count(anchor)==1;s=s.replace(anchor,anchor+'from source_dotted_note_reflow import plan as dotted_reflow_plan\nfrom source_dotted_note_export import apply as dotted_reflow_apply\n')
anchor="ap.add_argument('--no-multirole-clock',action='store_true');";assert s.count(anchor)==1;s=s.replace(anchor,anchor+"ap.add_argument('--no-dotted-note-reflow',action='store_true');")
anchor="'source_multirole_clock_enabled':not a.no_multirole_clock,";assert s.count(anchor)==1;s=s.replace(anchor,anchor+"'source_dotted_note_reflow_enabled':not a.no_dotted_note_reflow,")
anchor='        row.update(page=page,candidate_sha256=sha(candidate));';assert s.count(anchor)==1
added="""        if not a.no_dotted_note_reflow:
            plan=dotted_reflow_plan(case/'source.png',case/'source.musicxml',case/'tokens.json',stage/'augmented-segmentation.json',stage/'beam-graph.json',candidate);(folder/'dotted-reflow-plan.json').write_text(json.dumps(plan,indent=2));target=folder/'dotted-reflow.musicxml';audit=dotted_reflow_apply(plan,candidate,target);validator.assertValid(etree.parse(str(target)));(folder/'dotted-reflow-audit.json').write_text(json.dumps(audit,indent=2));row.update(candidate_before_dotted_note_reflow=str(candidate),candidate=str(target),source_dotted_note_reflow_changes=audit['changes']);candidate=target
"""
s=s.replace(anchor,added+anchor).replace("'multirole_changes':row.get('source_multirole_changes',[]),","'multirole_changes':row.get('source_multirole_changes',[]),'dotted_note_reflow_changes':row.get('source_dotted_note_reflow_changes',[]),");p.write_text(s)
files={Path(r['path'])for r in old}|{ROOT/'experimental'/n for n in names};frozen=[{'path':str(p),'sha256':sha(p)}for p in sorted(files)];assert len(frozen)==235
(OUT/'stack-integrated-frozen.json').write_text(json.dumps(frozen,indent=2));print('Integrated',names,'frozen entries',len(frozen))
