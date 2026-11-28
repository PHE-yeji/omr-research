import hashlib
import json
import shutil
from pathlib import Path

R=Path(__file__).resolve().parents[1];O=R/'round67';load=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
old=load(R/'round66/stack-final-frozen.json');assert len(old)==272 and all(sha(q['path'])==q['sha256']for q in old)
q=load(O/'tie-order-controls-v1/results.json');assert q['all_passed']and q['passed']==19
assert load(O/'second-importer-verification.json')['all_passed']
e=load(O/'satie-development-evaluation-v1.json');assert e['strict']['full_equal']and e['actual_midi']['full_equal']and e['actual_midi']['matches']==455 and e['actual_midi']['old_matches_lost']==0
for i in [0,1]:
 q=load(O/f'prior-regression-{i}-v1/results.json');assert q['completed']==q['total']and all(not r['proposals']and not r['changes']and r['source_unchanged']for r in q['rows'])
for name in ['schumann','mendelssohn']:assert not load(O/f'{name}-order-only/audit.json')['changes']
name='source_verified_tie_order.py';proto=[{'path':str(O/name),'sha256':sha(O/name)}];assert not(O/'prototype-frozen.json').exists();(O/'prototype-frozen.json').write_text(json.dumps(proto,indent=2))
snapshot=O/'before-integration';snapshot.mkdir(exist_ok=False)
for p in [R/'run_source_supported.py',R/'experimental/README.md',*sorted((R/'experimental').glob('*.py'))]:
 t=snapshot/p.relative_to(R);t.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,t)
(snapshot/'stack272.json').write_text(json.dumps(old,indent=2));p=R/'experimental'/name;assert not p.exists();shutil.copy2(O/name,p)
p=R/'run_source_supported.py';s=p.read_text();anchor='from source_complete_retained_export import apply as retained_chord_apply';assert s.count(anchor)==1;s=s.replace(anchor,anchor+'\nfrom source_verified_tie_order import plan as tie_order_plan,apply as tie_order_apply')
anchor="ap.add_argument('--no-retained-chord-union',action='store_true');";assert s.count(anchor)==1;s=s.replace(anchor,anchor+"ap.add_argument('--no-verified-tie-order',action='store_true');")
anchor="'source_retained_chord_union_enabled':not a.no_retained_chord_union,";assert s.count(anchor)==1;s=s.replace(anchor,anchor+"'source_verified_tie_order_enabled':not a.no_verified_tie_order,")
anchor="final=out/'candidate.musicxml';tie_audit=";assert s.count(anchor)==1;s=s.replace(anchor,"final=out/'before-verified-tie-order.musicxml';tie_audit=")
anchor="    validator.assertValid(etree.parse(str(final)));record.update(candidate_before_document_ties=";assert s.count(anchor)==1
block="""    validator.assertValid(etree.parse(str(final)));before_order=final;final=out/'candidate.musicxml';order_audit={'changes':[]}
    if not a.no_verified_tie_order:
        order=tie_order_plan(before_order);(out/'verified-tie-order-plan.json').write_text(json.dumps(order,indent=2));order_audit=tie_order_apply(order,before_order,final);(out/'verified-tie-order-audit.json').write_text(json.dumps(order_audit,indent=2))
    else:final.write_bytes(before_order.read_bytes())
    record.update(candidate_before_verified_tie_order=str(before_order),source_verified_tie_order_changes=order_audit['changes'])
    validator.assertValid(etree.parse(str(final)));record.update(candidate_before_document_ties="""
s=s.replace(anchor,block);p.write_text(s)
freeze=[{'path':q['path'],'sha256':sha(q['path'])}for q in old]+[{'path':str(R/'experimental'/name),'sha256':sha(R/'experimental'/name)}];freeze.sort(key=lambda q:q['path']);assert len(freeze)==273
(O/'stack-integrated-frozen.json').write_text(json.dumps(freeze,indent=2));print('Integrated verified existing tie order;273 frozen inputs')
