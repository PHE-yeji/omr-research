import ast,hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round36';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();frozen=json.loads((ROOT/'round34/unseen-new-work/frozen-before-acquisition.json').read_text());assert all(sha(r['path'])==r['sha256']for r in frozen)
assert json.loads((OUT/'controls/results.json').read_text())['passed']==16
reg=[json.loads((OUT/f'regression-{i}/results.json').read_text())for i in [0,1]];assert sum(r['completed']for r in reg)==33 and all(r['completed']==r['total']for r in reg)and all(not row['proposals']for r in reg for row in r['rows'])
backup=OUT/'before-integration';backup.mkdir(exist_ok=True);assert not(backup/'run_free_cadenza.py').exists();shutil.copy2(ROOT/'run_free_cadenza.py',backup/'run_free_cadenza.py')
copies=[('overlapped_rest.py','source_overlapped_rest.py'),('source_alternating_clock.py','source_alternating_clock.py'),('export_alternating_clock.py','source_alternating_export.py')]
for original,name in copies:
    source=(OUT/original).read_text(encoding='utf-8').replace("str(ROOT/'round36'),",'').replace('from overlapped_rest import','from source_overlapped_rest import');target=ROOT/'rhythm'/name;assert not target.exists();target.write_text(source,encoding='utf-8')
p=ROOT/'run_free_cadenza.py';s=p.read_text(encoding='utf-8');needle="    ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()";assert s.count(needle)==1;s=s.replace(needle,"    ap.add_argument('--source-alternating-clock',action='store_true',help='Experimental: complete source-proved straight cross-staff paired-beam clock with independent held/rest roles; preserves pitches, note inventory and written values')\n"+needle)
needle="              'reference_used_for_inference':False,'code':frozen,'pages':[]}";assert s.count(needle)==1;s=s.replace(needle,"              'source_alternating_clock_enabled':args.source_alternating_clock,\n"+needle)
needle='        schema.assertValid(etree.parse(str(candidate)))';assert s.count(needle)==1
code='''        alternating_measures=[];alternating_audit={'changes':[],'withheld':[]}
        if args.source_alternating_clock:
            from source_alternating_clock import plan as plan_alternating
            from source_alternating_export import apply as apply_alternating
            alternating_plan=plan_alternating(case/'source.png',case/'source.musicxml',case/'tokens.json',seg,beams['unit'])
            (folder/'source-alternating-plan.json').write_text(json.dumps(alternating_plan,indent=2))
            if alternating_plan['proposals']:
                saved=folder/'candidate-before-source-alternating.musicxml';shutil.copy2(candidate,saved)
                alternating_audit=apply_alternating(alternating_plan,saved,candidate)
            (folder/'source-alternating-audit.json').write_text(json.dumps(alternating_audit,indent=2))
            alternating_measures=[p['measure']for p in alternating_audit['changes']]
'''
s=s.replace(needle,code+needle);needle="        manifest['pages'].append(row)";assert s.count(needle)==1;s=s.replace(needle,"        row['source_alternating_clock_measures']=alternating_measures\n        row['source_alternating_clock_withheld']=len(alternating_audit['withheld'])\n        row['changed_measures']=sorted(set(row['changed_measures'])|set(alternating_measures))\n"+needle);ast.parse(s);p.write_text(s,encoding='utf-8')
func=lambda p:{n.name:ast.dump(n,include_attributes=False)for n in ast.parse(Path(p).read_text(encoding='utf-8')).body if isinstance(n,ast.FunctionDef)}
for original,name in copies:assert func(OUT/original)==func(ROOT/'rhythm'/name)
result={'new_flag':'--source-alternating-clock','default_enabled':False,'new_modules':[name for _,name in copies],'all_function_asts_match_prototypes':True,'old_source_files_changed':[r['path']for r in frozen if sha(r['path'])!=r['sha256']],'note_pitches_inventory_written_values_preserved':True,'volta_experiment_not_integrated':True};assert result['old_source_files_changed']==[str(ROOT/'run_free_cadenza.py')];(OUT/'integration.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
