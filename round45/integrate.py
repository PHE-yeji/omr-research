"""Integrate the separately verified, default-off rest pass; freeze all inputs."""
import hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round45';load=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
old=load(ROOT/'round44/stack-final-frozen.json');assert all(sha(r['path'])==r['sha256']for r in old)
for page in [1,2]:assert load(OUT/f'source-controls-v3-page{page}/results.json')['all_passed']
for path in ['dot-controls-v5/results.json','export-controls/results.json','absence-controls-v2-0/results.json','absence-controls-v2-1/results.json']:assert load(OUT/path)['all_passed']
before=OUT/'before-integration';before.mkdir(exist_ok=False);shutil.copy2(ROOT/'run_free_cadenza.py',before/'run_free_cadenza.py')
assets={'MScore.otf':'MScore.otf','MScore-LICENSE.txt':'MScore-LICENSE.txt','MuseScore-fonts-README.md':'MScore-README.md','source.json':'MScore-SOURCE.json'}
for name,target in assets.items():
    destination=ROOT/'accidental-cnn/fonts'/target;assert not destination.exists();shutil.copy2(OUT/'fonts'/name,destination)
modules=['source_legacy_accidental_shapes.py','source_legacy_glyph_ownership.py','source_legacy_header_key.py','source_legacy_sign_exclusion.py','source_proved_rest_absence.py','source_restful_partition.py','source_actual_rests.py','source_rest_clock.py','source_rest_export.py']
for name in modules:
    path=OUT/name;text=path.read_text(encoding='utf-8').replace("ROOT/'round45/fonts/MScore.otf'","ROOT/'accidental-cnn/fonts/MScore.otf'").replace("(ROOT/'round45/fonts'/fontname)if fontname=='MScore.otf'else ROOT/'accidental-cnn/fonts'/fontname","ROOT/'accidental-cnn/fonts'/fontname");assert 'round45/'not in text;path.write_text(text,encoding='utf-8');destination=ROOT/'rhythm'/name;assert not destination.exists();shutil.copy2(path,destination)
runner=ROOT/'run_free_cadenza.py';text=runner.read_text(encoding='utf-8')
def replace(old,new):
    global text
    assert text.count(old)==1,old[:100];text=text.replace(old,new)
replace("    ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()", "    ap.add_argument('--source-rest-clocks',action='store_true',help='Experimental: bind actual undotted rest glyphs and rebuild complete source clocks; omit model rests only after positive-symbol ownership and actual blank-source proof')\n    ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()")
replace("    manifest={'experimental':True", "    if args.source_rest_clocks:\n        frozen.extend({'path':str(p),'sha256':sha(p)}for p in [ROOT/'accidental-cnn/fonts'/name for name in ['MScore.otf','MScore-LICENSE.txt','MScore-README.md','MScore-SOURCE.json']])\n    manifest={'experimental':True")
replace("              'source_counterstem_clock_enabled':args.source_counterstem_clock,", "              'source_counterstem_clock_enabled':args.source_counterstem_clock,\n              'source_rest_clocks_enabled':args.source_rest_clocks,")
replace("            counterstem_measures=sorted({p['measure']for p in counterstem_audit['changes']})", "            counterstem_measures=sorted({p['measure']for p in counterstem_audit['changes']})\n        rest_measures=[];rest_audit={'changes':[],'withheld':[]}\n        if args.source_rest_clocks:\n            from source_rest_clock import plan as plan_rests\n            from source_rest_export import apply as apply_rests\n            rest_plan=plan_rests(case/'source.png',case/'source.musicxml',case/'tokens.json',seg,beams['unit'],candidate)\n            (folder/'source-rest-plan.json').write_text(json.dumps(rest_plan,indent=2))\n            if rest_plan['proposals']:\n                saved=folder/'candidate-before-source-rest.musicxml';shutil.copy2(candidate,saved)\n                rest_audit=apply_rests(rest_plan,saved,candidate)\n            (folder/'source-rest-audit.json').write_text(json.dumps(rest_audit,indent=2))\n            rest_measures=sorted({p['measure']for p in rest_audit['changes']})")
replace("        row['changed_measures']=sorted(set(row['changed_measures'])|set(counterstem_measures))", "        row['changed_measures']=sorted(set(row['changed_measures'])|set(counterstem_measures))\n        row['source_rest_clock_measures']=rest_measures\n        row['source_rest_clock_withheld']=len(rest_audit['withheld'])\n        row['changed_measures']=sorted(set(row['changed_measures'])|set(rest_measures))")
runner.write_text(text,encoding='utf-8');compile(text,str(runner),'exec')
for name in modules:compile((ROOT/'rhythm'/name).read_text(encoding='utf-8'),name,'exec')
for r in old:assert sha(before/'run_free_cadenza.py'if Path(r['path'])==runner else r['path'])==r['sha256']
production=sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py'))+[runner,ROOT/'accidental-cnn/glyph_reader.py',ROOT/'accidental-cnn/experiment3/model.pt']
freeze=lambda paths:[{'path':str(p),'sha256':sha(p)}for p in sorted(set(map(Path,paths)))]
stack=freeze([r['path']for r in old]+[ROOT/'rhythm'/n for n in modules]+[ROOT/'accidental-cnn/fonts'/n for n in assets.values()]);assert len(stack)==len(old)+len(modules)+len(assets)
(OUT/'production-frozen.json').write_text(json.dumps(freeze(production),indent=2));(OUT/'stack-integration-frozen.json').write_text(json.dumps(stack,indent=2));(OUT/'integration.json').write_text(json.dumps({'flag':'--source-rest-clocks','default_enabled':False,'modules':modules,'production_files':len(production),'stack_entries':len(stack),'all_previous_entries_preserved_except_saved_runner':True,'new_font_assets':list(assets.values())},indent=2));print(json.dumps({'production_files':len(production),'stack_entries':len(stack)}))
