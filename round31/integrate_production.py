"""Stage an optional entrypoint while frozen prototype regression continues."""
import ast,hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round31';before=OUT/'before-production-integration';before.mkdir(exist_ok=True)
for r in json.loads((ROOT/'round30/production-frozen.json').read_text()):assert hashlib.sha256(Path(r['path']).read_bytes()).hexdigest()==r['sha256'],r['path']
shutil.copy2(ROOT/'run_free_cadenza.py',before/'run_free_cadenza.py');shutil.copy2(ROOT/'round30/production-frozen.json',before/'production75-frozen.json')
mapping={'source_role_geometry.py':'source_physical_role_geometry.py','physical_roles.py':'source_physical_role_clock.py','export_roles.py':'source_physical_role_export.py'};proof=[]
for old,new in mapping.items():
    source=(OUT/old).read_text(encoding='utf-8');tree=ast.parse(source);code=source.replace("str(ROOT/'round31'),",'').replace('from source_role_geometry import geometry','from source_physical_role_geometry import geometry')
    if old=='export_roles.py':code=code.split("if __name__=='__main__':")[0]
    a=[ast.dump(n,include_attributes=False)for n in tree.body if isinstance(n,ast.FunctionDef)];b=[ast.dump(n,include_attributes=False)for n in ast.parse(code).body if isinstance(n,ast.FunctionDef)];assert a==b,new;(ROOT/'rhythm'/new).write_text(code,encoding='utf-8');proof.append({'prototype':old,'production':new,'all_function_asts_identical':True})
runner=(ROOT/'run_free_cadenza.py').read_text(encoding='utf-8');anchor="    ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()";assert runner.count(anchor)==1;runner=runner.replace(anchor,"    ap.add_argument('--source-physical-role-clock',action='store_true',help='Experimental: reconstruct complete measured source roles with independent held notes, printed tuplets and guarded missing/duplicate model notes; requires --glyph-model')\n"+anchor)
anchor="    if args.source_anchor_clock and not args.glyph_model:ap.error('--source-anchor-clock requires --glyph-model')";assert runner.count(anchor)==1;runner=runner.replace(anchor,anchor+"\n    if args.source_physical_role_clock and not args.glyph_model:ap.error('--source-physical-role-clock requires --glyph-model')")
runner=runner.replace("              'source_numbered_clock_enabled':args.source_numbered_clock,","              'source_numbered_clock_enabled':args.source_numbered_clock,\n              'source_physical_role_clock_enabled':args.source_physical_role_clock,")
anchor="        schema.assertValid(etree.parse(str(candidate)))";step="""        physical_measures=[];physical_audit={'changes':[],'withheld':[],'already_correct_measures':[]}
        if args.source_physical_role_clock:
            from source_physical_role_clock import plan as plan_physical_roles
            from source_physical_role_export import apply as apply_physical_roles
            physical_plan=plan_physical_roles(case/'source.png',case/'source.musicxml',case/'tokens.json',seg,beams,graph['octave_spans'],args.glyph_model)
            physical_plan['source_candidate_sha256']=sha(candidate)
            (folder/'source-physical-role-plan.json').write_text(json.dumps(physical_plan,indent=2))
            if physical_plan['proposals']:
                shutil.copy2(candidate,folder/'candidate-before-source-physical-roles.musicxml')
                physical_audit=apply_physical_roles(physical_plan,candidate,case/'source.png',case/'tokens.json',candidate)
            (folder/'source-physical-role-audit.json').write_text(json.dumps(physical_audit,indent=2))
            physical_measures=[p['measure']for p in physical_audit['changes']]
""";assert runner.count(anchor)==1;runner=runner.replace(anchor,step+anchor);runner=runner.replace('|set(numbered_measures)),','|set(numbered_measures)|set(physical_measures)),');runner=runner.replace("             'source_numbered_clock_measures':numbered_measures,","             'source_physical_role_clock_measures':physical_measures,\n             'source_physical_role_clock_withheld':len(physical_audit['withheld']),\n             'source_numbered_clock_measures':numbered_measures,")
(ROOT/'run_free_cadenza.py').write_text(runner,encoding='utf-8');(OUT/'production-integration.json').write_text(json.dumps({'new_option':'--source-physical-role-clock','default_enabled':False,'original75files_verified_before_staging':True,'function_ast_proofs':proof,'acceptance_not_yet_complete':True},indent=2));print('Staged optional physical-role clock; all function ASTs identical to frozen prototypes.')
