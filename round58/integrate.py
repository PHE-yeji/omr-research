import hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round58';load=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
old=load(ROOT/'round57/stack-final-frozen.json');assert len(old)==223 and all(sha(Path(r['path']))==r['sha256']for r in old)
prototype=load(OUT/'prototype-frozen-v18.json');assert len(prototype)==8 and all(sha(Path(r['path']))==r['sha256']for r in prototype)
for name in ['mixed-controls-v2','fast-flag-controls-0-v2','fast-flag-controls-1-v2','source-controls-0-v3','source-controls-1-v3','export-controls-0-v3','export-controls-1-v3','numeral-controls-0-v7','numeral-controls-1-v7']:
    assert load(OUT/name/'results.json')['all_passed']
assert load(OUT/'actual-curve-numeral-controls/results.json')['all_passed']
assert load(OUT/'lazy-numeral-equivalence-final.json')['all_passed']
assert load(OUT/'fast-flag-equivalence-v2.json')['all_passed']and load(OUT/'render-verification.json')['all_passed']
import xml.etree.ElementTree as ET
normal=lambda p:ET.tostring(ET.parse(p).getroot())
assert all(normal(OUT/f'export-controls-{i}-v3/positive.musicxml')==normal(OUT/'page1-development-v3.musicxml')for i in [0,1])
for i in [0,1]:
    p=load(OUT/f'prior-regression-{i}-v1/results.json');assert p['completed']==p['total']and all(not r['proposals']and r['original_candidate_unchanged']for r in p['rows'])
names=['source_extended_stem.py','source_mixed_bodies.py','source_fast_flags.py','source_stem_role_values.py','source_role_inventory.py','source_owned_beam_numerals.py','source_multirole_clock.py','source_multirole_export.py']
snapshot=OUT/'before-integration';snapshot.mkdir(exist_ok=False)
for p in [ROOT/'run_source_supported.py',ROOT/'experimental/README.md',*sorted((ROOT/'experimental').glob('*.py'))]:
    target=snapshot/p.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target)
(snapshot/'stack223.json').write_text(json.dumps(old,indent=2))
for name in names:
    target=ROOT/'experimental'/name;assert not target.exists();shutil.copy2(OUT/name,target)
p=ROOT/'run_source_supported.py';s=p.read_text();anchor='from source_grace_chord_export import apply as grace_chord_apply\n';assert s.count(anchor)==1;s=s.replace(anchor,anchor+'from source_multirole_clock import plan as multirole_plan\nfrom source_multirole_export import apply as multirole_apply\n')
anchor="ap.add_argument('--no-grace-chord',action='store_true');";assert s.count(anchor)==1;s=s.replace(anchor,anchor+"ap.add_argument('--no-multirole-clock',action='store_true');")
anchor="'source_grace_chord_enabled':not a.no_grace_chord,";assert s.count(anchor)==1;s=s.replace(anchor,anchor+"'source_multirole_clock_enabled':not a.no_multirole_clock,")
anchor='        row.update(page=page,candidate_sha256=sha(candidate));';assert s.count(anchor)==1
added="""        if not a.no_multirole_clock:
            plan=multirole_plan(case/'source.png',case/'source.musicxml',case/'tokens.json',stage/'augmented-segmentation.json',stage/'beam-graph.json',candidate);(folder/'multirole-plan.json').write_text(json.dumps(plan,indent=2));target=folder/'multirole.musicxml';audit=multirole_apply(plan,candidate,target);validator.assertValid(etree.parse(str(target)));(folder/'multirole-audit.json').write_text(json.dumps(audit,indent=2));row.update(candidate_before_multirole_clock=str(candidate),candidate=str(target),source_multirole_changes=audit['changes']);candidate=target
"""
s=s.replace(anchor,added+anchor).replace("'grace_chord_changes':row.get('source_grace_chord_changes',[]),","'grace_chord_changes':row.get('source_grace_chord_changes',[]),'multirole_changes':row.get('source_multirole_changes',[]),");p.write_text(s)
files={Path(r['path'])for r in old}|{ROOT/'experimental'/n for n in names};frozen=[{'path':str(p),'sha256':sha(p)}for p in sorted(files)];assert len(frozen)==231
(OUT/'stack-integrated-frozen.json').write_text(json.dumps(frozen,indent=2));print(json.dumps({'new_modules':names,'frozen_entries':len(frozen)}))
