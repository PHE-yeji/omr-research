"""Integrate only after all source and exporter controls pass; preserve207."""
import hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round56';load=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
previous=load(ROOT/'round55/stack-final-frozen.json');assert len(previous)==207 and all(sha(Path(r['path']))==r['sha256']for r in previous)
for i in [0,1]:
    assert load(OUT/f'source-controls-{i}-v2/results.json')['all_passed']
    assert load(OUT/f'export-controls-{i}-v3/results.json')['all_passed']
    regression=load(OUT/f'prior-regression-{i}-v2/results.json');assert regression['completed']==regression['total']and all(not r['proposals']and r['original_candidate_unchanged']for r in regression['rows'])
for p in ['geometry-controls/results.json','flag-exclusion-0/results.json','flag-exclusion-1/results.json','joined-digit-controls/results.json','export-protection-v3/results.json']:
    assert load(OUT/p)['all_passed']
names=['source_competing_staff_shapes.py','source_ruler_pitch_v2.py','source_bare_stem_value.py','source_shared_half_stem.py','source_full_group_rails.py','source_body_inventory_v2.py','source_competing_sign_exclusion.py','source_beam_digit_exclusion.py','source_body_clock.py','source_body_clock_export.py']
snap=OUT/'before-integration';snap.mkdir(exist_ok=False)
for p in [ROOT/'run_source_supported.py',ROOT/'experimental/README.md',*sorted((ROOT/'experimental').glob('*.py'))]:
    target=snap/p.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target)
(snap/'stack207.json').write_text(json.dumps(previous,indent=2))
for name in names:
    target=ROOT/'experimental'/name;assert not target.exists();shutil.copy2(OUT/name,target)
p=ROOT/'run_source_supported.py';s=p.read_text();old="from source_missing_body_export import apply as missing_body_apply\n";assert s.count(old)==1;s=s.replace(old,old+"from source_body_clock import plan as body_clock_plan\nfrom source_body_clock_export import apply as body_clock_apply\n")
old="ap.add_argument('--no-missing-body',action='store_true');";assert s.count(old)==1;s=s.replace(old,old+"ap.add_argument('--no-body-clock',action='store_true');")
old="'source_missing_body_enabled':not a.no_missing_body,";assert s.count(old)==1;s=s.replace(old,old+"'source_body_clock_enabled':not a.no_body_clock,")
old="        row.update(page=page,candidate_sha256=sha(candidate));";assert s.count(old)==1
added="""        if not a.no_body_clock:
            plan=body_clock_plan(case/'source.png',case/'source.musicxml',case/'tokens.json',stage/'augmented-segmentation.json',stage/'beam-graph.json',candidate);(folder/'body-clock-plan.json').write_text(json.dumps(plan,indent=2));target=folder/'body-clock.musicxml';audit=body_clock_apply(plan,candidate,target);validator.assertValid(etree.parse(str(target)));(folder/'body-clock-audit.json').write_text(json.dumps(audit,indent=2));row.update(candidate_before_body_clock=str(candidate),candidate=str(target),source_body_clock_changes=audit['changes']);candidate=target
"""
s=s.replace(old,added+old).replace("'missing_body_changes':row.get('source_missing_body_changes',[]),","'missing_body_changes':row.get('source_missing_body_changes',[]),'body_clock_changes':row.get('source_body_clock_changes',[]),")
p.write_text(s)
files={Path(r['path'])for r in previous}|{ROOT/'experimental'/n for n in names};frozen=[{'path':str(p),'sha256':sha(p)}for p in sorted(files)];assert len(frozen)==217
(OUT/'stack-integrated-frozen.json').write_text(json.dumps(frozen,indent=2));print(json.dumps({'integrated_entries':len(frozen),'new_modules':names}))
