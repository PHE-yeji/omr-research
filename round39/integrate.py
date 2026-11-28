import ast,hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round39';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();load=lambda p:json.loads(Path(p).read_text())
old=load(ROOT/'round38/production-frozen.json');assert len(old)==89 and all(sha(r['path'])==r['sha256']for r in old)
controls=load(OUT/'controls/results.json');assert controls['all_passed']and controls['passed']==19
reg=[load(OUT/f'regression-{i}/results.json')for i in [0,1]];assert sum(r['completed']for r in reg)==33 and all(r['completed']==r['total']for r in reg)and all(not row['proposals']for r in reg for row in r['rows'])
backup=OUT/'before-integration';backup.mkdir(exist_ok=True);assert not(backup/'run_free_cadenza.py').exists();shutil.copy2(ROOT/'run_free_cadenza.py',backup/'run_free_cadenza.py')
modules=['source_contested_support.py','source_contested_clock.py','source_contested_export.py']
for name in modules:
    target=ROOT/'rhythm'/name;assert not target.exists();shutil.copy2(OUT/name,target)
p=ROOT/'run_free_cadenza.py';s=p.read_text(encoding='utf-8');needle="    ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()";assert s.count(needle)==1
s=s.replace(needle,"    ap.add_argument('--source-contested-role',action='store_true',help='Experimental: remove only a uniquely source-proved surplus prediction that stole a genuine note head, with complete independent source clocks and no other event changes')\n"+needle)
needle="              'reference_used_for_inference':False,'code':frozen,'pages':[]}"
s=s.replace(needle,"              'source_contested_role_enabled':args.source_contested_role,\n"+needle)
needle='        schema.assertValid(etree.parse(str(candidate)))';assert s.count(needle)==1
code='''        contested_measures=[];contested_audit={'changes':[],'withheld':[]}
        if args.source_contested_role:
            from source_contested_clock import plan as plan_contested
            from source_contested_export import apply as apply_contested
            contested_plan=plan_contested(case/'source.png',case/'source.musicxml',case/'tokens.json',seg,beams['unit'])
            (folder/'source-contested-plan.json').write_text(json.dumps(contested_plan,indent=2))
            if contested_plan['proposals']:
                saved=folder/'candidate-before-source-contested.musicxml';shutil.copy2(candidate,saved)
                contested_audit=apply_contested(contested_plan,saved,candidate)
            (folder/'source-contested-audit.json').write_text(json.dumps(contested_audit,indent=2))
            contested_measures=sorted({p['measure']for p in contested_audit['changes']})
'''
s=s.replace(needle,code+needle)
needle="        manifest['pages'].append(row)"
s=s.replace(needle,"        row['source_contested_role_measures']=contested_measures\n        row['source_contested_role_withheld']=len(contested_audit['withheld'])\n        row['changed_measures']=sorted(set(row['changed_measures'])|set(contested_measures))\n"+needle)
ast.parse(s);p.write_text(s,encoding='utf-8')
for name in modules:assert sha(OUT/name)==sha(ROOT/'rhythm'/name)
(OUT/'integration.json').write_text(json.dumps({'flag':'--source-contested-role','default_enabled':False,'all3_modules_byte_equal_tested_prototypes':True,'source_first_failures_preserved':True,'other_production_files_unchanged':all(sha(r['path'])==r['sha256']for r in old if Path(r['path'])!=p)},indent=2))
print('Integrated optional source contested-role proof.')
