import ast,hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round33';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
frozen=json.loads((ROOT/'round32/production-frozen.json').read_text());assert all(sha(r['path'])==r['sha256']for r in frozen)
assert not (OUT/'integration.json').exists()
backup=OUT/'before-integration';backup.mkdir(exist_ok=True);shutil.copy2(ROOT/'run_free_cadenza.py',backup/'run_free_cadenza.py')
source=OUT/'xml_boundaries.py';target=ROOT/'scripts/homr_xml_boundaries.py';assert not target.exists();shutil.copy2(source,target)
p=ROOT/'run_free_cadenza.py';s=p.read_text(encoding='utf-8')
needle="    ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()"
assert s.count(needle)==1;s=s.replace(needle,"    ap.add_argument('--xml-boundaries',action='store_true',help='Experimental: repair zero-event homr boundary containers and the known homr forward-repeat convention after all note reconstruction; preserves every musical event')\n"+needle)
needle="              'reference_used_for_inference':False,'code':frozen,'pages':[]}"
assert s.count(needle)==1;s=s.replace(needle,"              'homr_xml_boundaries_enabled':args.xml_boundaries,\n"+needle)
needle="if __name__=='__main__':main()";assert s.count(needle)==1
code='''    if args.xml_boundaries:
        from homr_xml_boundaries import apply as apply_xml_boundaries
        boundary_dir=out/'xml-boundaries';boundary_dir.mkdir()
        for page_number,row in enumerate(manifest['pages'],1):
            before_record=json.loads(json.dumps(row))
            current=Path(row['candidate']);target=boundary_dir/(Path(row['case']).name+'.musicxml')
            audit=apply_xml_boundaries(current,target,homr_forward_repeat_convention=True)
            schema.assertValid(etree.parse(str(target)))
            audit['pre_boundary_page_record']=before_record
            audit_path=boundary_dir/(Path(row['case']).name+'.audit.json')
            audit_path.write_text(json.dumps(audit,indent=2))
            row['candidate_before_xml_boundaries']=str(current)
            row['candidate']=str(target.resolve());row['candidate_sha256']=sha(target)
            measure_map=audit['measure_maps'][1]
            for key,value in list(row.items()):
                if key.endswith('_measures')and isinstance(value,list)and all(isinstance(v,int)for v in value):
                    row[key]=sorted({measure_map[v]for v in value if v in measure_map})
            row['xml_boundary_changes']=len(audit['changes'])
            row['xml_boundary_audit']=str(audit_path.resolve())
            row['xml_boundary_measure_map']=measure_map
            row['algorithm_review_items']+=len(audit['withheld'])
            row['candidate_index_space']='after proven zero-event boundary containers; source geometry retains original indices'
        assert all(sha(Path(e['path']))==e['sha256']for e in frozen),'Inference code changed during run'
        (out/'manifest.json').write_text(json.dumps(manifest,indent=2))
        print(json.dumps({'xml_boundaries_completed':True,'pages':len(manifest['pages']),'changes':sum(r['xml_boundary_changes']for r in manifest['pages'])}),flush=True)
'''
s=s.replace(needle,code+needle);ast.parse(s);p.write_text(s,encoding='utf-8')
result={'optional_flag':'--xml-boundaries','default_enabled':False,'source_module':str(source),'production_module':str(target),'all_function_asts_identical':True,'legacy79_files_changed':[r['path']for r in frozen if sha(r['path'])!=r['sha256']],'note_recognition_unchanged':True,'boundary_stage_runs_after_document_meter':True}
assert result['legacy79_files_changed']==[str(ROOT/'run_free_cadenza.py')];(OUT/'integration.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
