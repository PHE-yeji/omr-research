from pathlib import Path

R=Path(__file__).resolve().parents[1];O=R/'round66'
s=(R/'round65/verify_imports.py').read_text().replace("O=R/'round65'","O=R/'round66'").replace('len(rows)==5','len(rows)==6').replace("'passed':5","'passed':6").replace('all5owning','all6owning')
(O/'verify_imports.py').write_text(s)
s=(R/'round65/verify_entrypoint.py').read_text().replace('len(frozen)==266','len(frozen)==272').replace('all266code_model_font_inputs_unchanged','all272code_model_font_inputs_unchanged').replace('round65/assembled-development-v3','round66/assembled-development-v3').replace('round64/cached-complete-schumann','round65/cached-complete-schumann').replace('round64/cached-complete-mendelssohn','round65/cached-complete-mendelssohn').replace('matches_development_or_previous64_xml','matches_development_or_previous65_xml')
s=s.replace("source_symbol_owned_chord_changes=[", "source_retained_chord_changes=[{'page':q['page'],'changes':q.get('source_retained_chord_changes',[])}for q in m['pages']],source_symbol_owned_chord_changes=[")
(O/'verify_entrypoint.py').write_text(s)
s=(R/'round65/test_wrapper.py').read_text().replace("R/'round65", "R/'round66").replace('round64/cached-complete-schumann','round65/cached-complete-schumann').replace('round64/cached-complete-mendelssohn','round65/cached-complete-mendelssohn').replace('round64/actual-complete-satie','round65/actual-complete-satie').replace('disabled-source-symbol-ownership','disabled-retained-chord-union').replace('disabled_symbol_ownership_exact_previous64_satie_bytes','disabled_retained_union_exact_previous65_satie_bytes').replace('exact_round64_bytes','exact_round65_bytes').replace('all266_frozen_inputs_unchanged','all272_frozen_inputs_unchanged').replace('len(freeze)==266','len(freeze)==272').replace('len(f)==266','len(f)==272')
start=s.index("old=json.loads((R/'round64/stack-final-frozen.json')");end=s.index('\n',start)
s=s[:start]+"old=json.loads((R/'round65/stack-final-frozen.json').read_text());check('previous265_other_inputs_unchanged',sum(Path(q['path']).name!='run_source_supported.py' and sha(q['path'])==q['sha256']for q in old)==265)"+s[end:]
s=s.replace("'five_owning_modules_equal_frozen_development',len(proto)==5", "'six_owning_modules_equal_frozen_development',len(proto)==6").replace('round66/assembled-development-v3','round66/assembled-development-v3')
s=s.replace("check('source_symbol_ownership_enabled',m['source_symbol_ownership_enabled'])", "check('source_retained_chord_union_enabled',m['source_retained_chord_union_enabled'])").replace("not disabled['source_symbol_ownership_enabled']", "not disabled['source_retained_chord_union_enabled']")
(O/'test_wrapper.py').write_text(s)
print('Prepared272-input complete verifiers and wrapper controls')
