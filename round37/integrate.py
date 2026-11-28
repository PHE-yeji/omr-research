import ast,hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round37';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();old=json.loads((ROOT/'round36/stack-final-frozen.json').read_text());assert all(sha(r['path'])==r['sha256']for r in old)
v=json.loads((OUT/'prototype-verification.json').read_text());assert not v['proposals']and v['source_controls']==[14,14]and v['old_actual_source_pages']==33
backup=OUT/'before-integration';backup.mkdir(exist_ok=True);assert not(backup/'run_free_cadenza.py').exists();shutil.copy2(ROOT/'run_free_cadenza.py',backup/'run_free_cadenza.py')
for name in ['source_clef_context.py','source_physical_staff.py']:
    target=ROOT/'rhythm'/name;assert not target.exists();text=(OUT/name).read_text(encoding='utf-8').replace(",str(ROOT/'round37')",'');target.write_text(text,encoding='utf-8')
p=ROOT/'run_free_cadenza.py';s=p.read_text(encoding='utf-8');needle="    ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()";assert s.count(needle)==1;s=s.replace(needle,"    ap.add_argument('--source-physical-staff',action='store_true',help='Experimental: repair only uniquely proved alternate physical staff using actual local clefs, pitch lattice, written values and an owned rail partner; changes no pitch or timing')\n"+needle)
needle="              'reference_used_for_inference':False,'code':frozen,'pages':[]}";assert s.count(needle)==1;s=s.replace(needle,"              'source_physical_staff_enabled':args.source_physical_staff,\n"+needle)
needle='        schema.assertValid(etree.parse(str(candidate)))';assert s.count(needle)==1
code='''        physical_staff_measures=[];physical_staff_audit={'changes':[],'withheld':[]}
        if args.source_physical_staff:
            from source_physical_staff import plan as plan_physical_staff,apply as apply_physical_staff
            staff_plan=plan_physical_staff(case/'source.png',case/'source.musicxml',case/'tokens.json',seg,beams['unit'],graph['octave_spans'])
            (folder/'source-physical-staff-plan.json').write_text(json.dumps(staff_plan,indent=2))
            if staff_plan['proposals']:
                saved=folder/'candidate-before-source-physical-staff.musicxml';shutil.copy2(candidate,saved)
                physical_staff_audit=apply_physical_staff(staff_plan,saved,candidate)
            (folder/'source-physical-staff-audit.json').write_text(json.dumps(physical_staff_audit,indent=2))
            physical_staff_measures=sorted({p['measure']for p in physical_staff_audit['changes']})
'''
s=s.replace(needle,code+needle);needle="        manifest['pages'].append(row)";s=s.replace(needle,"        row['source_physical_staff_measures']=physical_staff_measures\n        row['source_physical_staff_withheld']=len(physical_staff_audit['withheld'])\n        row['changed_measures']=sorted(set(row['changed_measures'])|set(physical_staff_measures))\n"+needle);ast.parse(s);p.write_text(s,encoding='utf-8')
func=lambda p:{n.name:ast.dump(n,include_attributes=False)for n in ast.parse(Path(p).read_text(encoding='utf-8')).body if isinstance(n,ast.FunctionDef)}
assert all(func(OUT/n)==func(ROOT/'rhythm'/n)for n in ['source_clef_context.py','source_physical_staff.py']);result={'optional_flag':'--source-physical-staff','default_enabled':False,'functions_match_prototypes':True,'only_previous_stack_file_changed':str(p),'source_pitch_time_note_count_values_unchanged':True,'full_playback_not_claimed_correct':True};(OUT/'integration.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
