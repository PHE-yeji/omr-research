import hashlib,json,shutil
from pathlib import Path
R=Path(__file__).resolve().parents[1];O=R/'round62';load=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
old=load(R/'round61/stack-final-frozen.json');assert len(old)==252 and all(sha(q['path'])==q['sha256']for q in old)
for name in ['controls-v2','complete-source-controls-v1','page-projection-controls-v1','document-regressions-v1']:assert load(O/name/'results.json')['all_passed'],name
e=load(O/'satie-development-evaluation-v1.json');assert e['strict']['matches']==284 and(e['actual_midi']['matches'],e['actual_midi']['observed'],e['actual_midi']['old_matching_events_lost'])==(439,457,0)
names=['source_volta_continuation_shapes.py','source_document_volta.py','source_document_volta_export.py'];proto=[{'path':str(O/n),'sha256':sha(O/n)}for n in names];assert not(O/'prototype-frozen.json').exists();(O/'prototype-frozen.json').write_text(json.dumps(proto,indent=2))
snapshot=O/'before-integration';snapshot.mkdir(exist_ok=False)
for p in [R/'run_source_supported.py',R/'experimental/README.md',*sorted((R/'experimental').glob('*.py'))]:
 target=snapshot/p.relative_to(R);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target)
(snapshot/'stack252.json').write_text(json.dumps(old,indent=2))
for n in names:
 target=R/'experimental'/n;assert not target.exists();shutil.copy2(O/n,target)
p=R/'run_source_supported.py';s=p.read_text();anchor='from source_joint_staff_export import apply as joint_staff_apply\n';assert s.count(anchor)==1;s=s.replace(anchor,anchor+'from source_document_volta_export import run as document_volta_run\n')
anchor="ap.add_argument('--no-joint-staff-clock',action='store_true');";assert s.count(anchor)==1;s=s.replace(anchor,anchor+"ap.add_argument('--no-document-volta',action='store_true');")
anchor="'source_joint_staff_clock_enabled':not a.no_joint_staff_clock,";assert s.count(anchor)==1;s=s.replace(anchor,anchor+"'source_document_volta_enabled':not a.no_document_volta,")
anchor="    root=ET.parse(record['pages'][0]['candidate']).getroot();part=root.find('part');part[:]=[];index=0\n";assert s.count(anchor)==1
added="""    record['source_supported_document_volta_changes']=[]
    if not a.no_document_volta:
        pages=[{k:r[k]for k in ['page','case','candidate','xml_boundary_measure_map']}for r in record['pages']];closing=document_volta_run(pages,out/'document-volta');record['source_supported_document_volta_changes']=closing['audit']['changes']
        for row,closed in zip(record['pages'],closing['pages']):
            validator.assertValid(etree.parse(closed['candidate']));row.update(candidate_before_document_volta=row['candidate'],candidate=closed['candidate'],candidate_sha256=sha(closed['candidate']))
        unchanged()
"""
s=s.replace(anchor,added+anchor);p.write_text(s)
files={Path(q['path'])for q in old}|{R/'experimental'/n for n in names};freeze=[{'path':str(p),'sha256':sha(p)}for p in sorted(files)];assert len(freeze)==255;(O/'stack-integrated-frozen.json').write_text(json.dumps(freeze,indent=2));print('integrated255')
