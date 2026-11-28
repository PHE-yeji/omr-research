import ast,hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round41';load=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();old=load(ROOT/'round40/production-frozen.json');assert len(old)==95 and all(sha(r['path'])==r['sha256']for r in old)
controls=load(OUT/'controls/results.json');assert controls['all_passed']and controls['passed']==33
reg=[load(OUT/f'regression-{i}/results.json')for i in [0,1]];assert sum(r['completed']for r in reg)==33 and all(r['completed']==r['total']for r in reg)and all(not row['proposals']for r in reg for row in r['rows'])
backup=OUT/'before-integration';backup.mkdir(exist_ok=True);assert not(backup/'run_free_cadenza.py').exists();shutil.copy2(ROOT/'run_free_cadenza.py',backup/'run_free_cadenza.py');modules=['source_quantized_values.py','source_local_rest.py','source_quantized_clock.py','source_quantized_export.py']
for name in modules:
    target=ROOT/'rhythm'/name;assert not target.exists();shutil.copy2(OUT/name,target)
p=ROOT/'run_free_cadenza.py';s=p.read_text(encoding='utf-8');needle="    ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()";assert s.count(needle)==1;s=s.replace(needle,"    ap.add_argument('--source-quantized-clock',action='store_true',help='Experimental: resolve only half-pixel stem boundaries and reconstruct complete source clocks, dropping unpitched-token rests only with independent blank-source proof')\n"+needle);needle="              'reference_used_for_inference':False,'code':frozen,'pages':[]}";s=s.replace(needle,"              'source_quantized_clock_enabled':args.source_quantized_clock,\n"+needle);needle='        schema.assertValid(etree.parse(str(candidate)))';assert s.count(needle)==1
code='''        quantized_measures=[];quantized_audit={'changes':[],'withheld':[]}
        if args.source_quantized_clock:
            from source_quantized_clock import plan as plan_quantized
            from source_quantized_export import apply as apply_quantized
            quantized_plan=plan_quantized(case/'source.png',case/'source.musicxml',case/'tokens.json',seg,beams['unit'])
            (folder/'source-quantized-plan.json').write_text(json.dumps(quantized_plan,indent=2))
            if quantized_plan['proposals']:
                saved=folder/'candidate-before-source-quantized.musicxml';shutil.copy2(candidate,saved)
                quantized_audit=apply_quantized(quantized_plan,saved,candidate)
            (folder/'source-quantized-audit.json').write_text(json.dumps(quantized_audit,indent=2))
            quantized_measures=sorted({p['measure']for p in quantized_audit['changes']})
'''
s=s.replace(needle,code+needle);needle="        manifest['pages'].append(row)";s=s.replace(needle,"        row['source_quantized_clock_measures']=quantized_measures\n        row['source_quantized_clock_withheld']=len(quantized_audit['withheld'])\n        row['changed_measures']=sorted(set(row['changed_measures'])|set(quantized_measures))\n"+needle);ast.parse(s);p.write_text(s,encoding='utf-8');assert all(sha(OUT/name)==sha(ROOT/'rhythm'/name)for name in modules);(OUT/'integration.json').write_text(json.dumps({'flag':'--source-quantized-clock','default_enabled':False,'all4_modules_byte_equal_tested_prototypes':True,'old_value_readers_unchanged':True,'all_first_failures_preserved':True},indent=2));print('Integrated optional half-pixel source clock.')
