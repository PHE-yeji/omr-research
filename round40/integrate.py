import ast,hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round40';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();load=lambda p:json.loads(Path(p).read_text())
old=load(ROOT/'round39/production-frozen.json');assert len(old)==92 and all(sha(r['path'])==r['sha256']for r in old)
controls=load(OUT/'controls/results.json');assert controls['all_passed']and controls['passed']==25
reg=[load(OUT/f'regression-{i}/results.json')for i in [0,1]];assert sum(r['completed']for r in reg)==33 and all(r['completed']==r['total']for r in reg)and all(not row['proposals']for r in reg for row in r['rows'])
backup=OUT/'before-integration';backup.mkdir(exist_ok=True);assert not(backup/'run_free_cadenza.py').exists();shutil.copy2(ROOT/'run_free_cadenza.py',backup/'run_free_cadenza.py')
modules=['source_mixed_lobes.py','source_mixed_clock.py','source_mixed_export.py']
for name in modules:
    target=ROOT/'rhythm'/name;assert not target.exists();shutil.copy2(OUT/name,target)
p=ROOT/'run_free_cadenza.py';s=p.read_text(encoding='utf-8');needle="    ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()";assert s.count(needle)==1
s=s.replace(needle,"    ap.add_argument('--source-mixed-clock',action='store_true',help='Experimental: separate source-proved hollow/filled bodies and reconstruct complete independent mixed-value streams with guarded added/surplus roles')\n"+needle)
needle="              'reference_used_for_inference':False,'code':frozen,'pages':[]}"
s=s.replace(needle,"              'source_mixed_clock_enabled':args.source_mixed_clock,\n"+needle)
needle='        schema.assertValid(etree.parse(str(candidate)))';assert s.count(needle)==1
code='''        mixed_measures=[];mixed_audit={'changes':[],'withheld':[]}
        if args.source_mixed_clock:
            from source_mixed_clock import plan as plan_mixed
            from source_mixed_export import apply as apply_mixed
            mixed_plan=plan_mixed(case/'source.png',case/'source.musicxml',case/'tokens.json',seg,beams['unit'])
            (folder/'source-mixed-plan.json').write_text(json.dumps(mixed_plan,indent=2))
            if mixed_plan['proposals']:
                saved=folder/'candidate-before-source-mixed.musicxml';shutil.copy2(candidate,saved)
                mixed_audit=apply_mixed(mixed_plan,saved,candidate)
            (folder/'source-mixed-audit.json').write_text(json.dumps(mixed_audit,indent=2))
            mixed_measures=sorted({p['measure']for p in mixed_audit['changes']})
'''
s=s.replace(needle,code+needle);needle="        manifest['pages'].append(row)";s=s.replace(needle,"        row['source_mixed_clock_measures']=mixed_measures\n        row['source_mixed_clock_withheld']=len(mixed_audit['withheld'])\n        row['changed_measures']=sorted(set(row['changed_measures'])|set(mixed_measures))\n"+needle)
ast.parse(s);p.write_text(s,encoding='utf-8');assert all(sha(OUT/name)==sha(ROOT/'rhythm'/name)for name in modules)
(OUT/'integration.json').write_text(json.dumps({'flag':'--source-mixed-clock','default_enabled':False,'all3_modules_byte_equal_tested_prototypes':True,'all_first_failures_preserved':True,'only_existing_production_file_changed':str(p)},indent=2));print('Integrated optional mixed-body source-clock stage.')
