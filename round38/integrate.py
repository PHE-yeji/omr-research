import ast,hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round38';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();frozen=json.loads((ROOT/'round37/production-frozen.json').read_text());assert len(frozen)==85 and all(sha(r['path'])==r['sha256']for r in frozen)
assert json.loads((ROOT/'round37/full-entrypoint-verification.json').read_text())['actual4_outputs_equal_independent_development_bytes'];assert json.loads((OUT/'controls/results.json').read_text())['passed']==12
reg=[json.loads((OUT/f'regression-{i}/results.json').read_text())for i in [0,1]];assert sum(r['completed']for r in reg)==33 and all(r['completed']==r['total']for r in reg)and all(not row['proposals']for r in reg for row in r['rows']);assert json.loads((ROOT/'round35/controls/results.json').read_text())['passed']==10
backup=OUT/'before-integration';backup.mkdir(exist_ok=True);assert not(backup/'run_free_cadenza.py').exists();shutil.copy2(ROOT/'run_free_cadenza.py',backup/'run_free_cadenza.py')
copies=[(OUT/'source_flag_anchored.py','source_flag_anchored.py'),(OUT/'source_shared_clock.py','source_shared_clock.py'),(OUT/'export_shared_clock.py','source_shared_export.py'),(ROOT/'round35/source_volta_close.py','source_volta_close.py')]
for source,name in copies:
    target=ROOT/'rhythm'/name;assert not target.exists();text=source.read_text(encoding='utf-8').replace("str(ROOT/'round38'),",'');target.write_text(text,encoding='utf-8')
p=ROOT/'run_free_cadenza.py';s=p.read_text(encoding='utf-8');needle="    ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()";assert s.count(needle)==1;s=s.replace(needle,"    ap.add_argument('--source-shared-clock',action='store_true',help='Experimental: restore a source-proved shared-head fast role only with opposite actual stems and three independently complete source clocks')\n    ap.add_argument('--source-volta-close',action='store_true',help='Experimental: restore a missing open volta endpoint proved by actual numeral, line, hook, grand-staff endpoint and later music; requires --xml-boundaries')\n"+needle)
needle="    if args.source_meter and (not args.pdf or args.pages):ap.error('--source-meter requires a complete --pdf with no --pages selection')";assert s.count(needle)==1;s=s.replace(needle,needle+"\n    if args.source_volta_close and not args.xml_boundaries:ap.error('--source-volta-close requires --xml-boundaries for explicit source measure mapping')")
needle="              'reference_used_for_inference':False,'code':frozen,'pages':[]}";s=s.replace(needle,"              'source_shared_clock_enabled':args.source_shared_clock,\n              'source_volta_close_enabled':args.source_volta_close,\n"+needle)
needle='        schema.assertValid(etree.parse(str(candidate)))';assert s.count(needle)==1
code='''        shared_measures=[];shared_audit={'changes':[],'withheld':[]}
        if args.source_shared_clock:
            from source_shared_clock import plan as plan_shared
            from source_shared_export import apply as apply_shared
            shared_plan=plan_shared(case/'source.png',case/'source.musicxml',case/'tokens.json',seg,beams['unit'])
            (folder/'source-shared-plan.json').write_text(json.dumps(shared_plan,indent=2))
            if shared_plan['proposals']:
                saved=folder/'candidate-before-source-shared.musicxml';shutil.copy2(candidate,saved)
                shared_audit=apply_shared(shared_plan,saved,candidate)
            (folder/'source-shared-audit.json').write_text(json.dumps(shared_audit,indent=2))
            shared_measures=sorted({p['measure']for p in shared_audit['changes']})
'''
s=s.replace(needle,code+needle);needle="        manifest['pages'].append(row)";s=s.replace(needle,"        row['source_shared_clock_measures']=shared_measures\n        row['source_shared_clock_withheld']=len(shared_audit['withheld'])\n        row['changed_measures']=sorted(set(row['changed_measures'])|set(shared_measures))\n"+needle)
needle="if __name__=='__main__':main()";assert s.count(needle)==1
code='''    if args.source_volta_close:
        from source_volta_close import detect as plan_volta_close,apply as apply_volta_close
        volta_dir=out/'source-volta-close';volta_dir.mkdir()
        for row in manifest['pages']:
            case=Path(row['case']);current=Path(row['candidate']);target=volta_dir/(case.name+'.musicxml')
            closing_plan=plan_volta_close(case/'source.png',case/'segmentation.json',case/'tokens.json',case/'source.musicxml',current,row['xml_boundary_measure_map'])
            (volta_dir/(case.name+'.plan.json')).write_text(json.dumps(closing_plan,indent=2))
            if closing_plan['proposals']:apply_volta_close(closing_plan,current,case/'source.png',target)
            else:shutil.copy2(current,target)
            schema.assertValid(etree.parse(str(target)))
            row['candidate_before_source_volta']=str(current);row['candidate']=str(target.resolve());row['candidate_sha256']=sha(target)
            row['source_volta_closed_measures']=sorted({p['end_measure']for p in closing_plan['proposals']})
            row['changed_measures']=sorted(set(row['changed_measures'])|set(row['source_volta_closed_measures']))
            row['algorithm_review_items']+=len(closing_plan['review'])
        assert all(sha(Path(e['path']))==e['sha256']for e in frozen),'Inference code changed during run'
        (out/'manifest.json').write_text(json.dumps(manifest,indent=2))
        print(json.dumps({'source_volta_closed':True,'pages':len(manifest['pages']),'changes':sum(len(r['source_volta_closed_measures'])for r in manifest['pages'])}),flush=True)
'''
s=s.replace(needle,code+needle);ast.parse(s);p.write_text(s,encoding='utf-8');func=lambda p:{n.name:ast.dump(n,include_attributes=False)for n in ast.parse(Path(p).read_text(encoding='utf-8')).body if isinstance(n,ast.FunctionDef)};assert all(func(source)==func(ROOT/'rhythm'/name)for source,name in copies)
result={'new_optional_flags':['--source-shared-clock','--source-volta-close'],'default_enabled':False,'new_modules':[name for _,name in copies],'all_functions_identical_to_tested_prototypes':True,'only_existing_production_file_changed':str(p),'volta_requires_explicit_xml_boundary_measure_map':True,'source_frozen_first_results_never_rewritten':True};(OUT/'integration.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
