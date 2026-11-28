from pathlib import Path

R=Path(__file__).resolve().parents[1];O=R/'round65'
s=(R/'round64/verify_entrypoint.py').read_text().replace('len(frozen)==261','len(frozen)==266').replace('all261code_model_font_inputs_unchanged','all266code_model_font_inputs_unchanged').replace('round64/assembled-development-v1','round65/assembled-development-v3').replace('round63/cached-complete-schumann-v2','round64/cached-complete-schumann').replace('round63/cached-complete-mendelssohn','round64/cached-complete-mendelssohn').replace('matches_development_or_previous63_xml','matches_development_or_previous64_xml')
s=s.replace("source_recovered_chord_changes=[", "source_symbol_owned_chord_changes=[{'page':q['page'],'changes':q.get('source_symbol_owned_chord_changes',[])}for q in m['pages']],source_recovered_chord_changes=[")
(O/'verify_entrypoint.py').write_text(s)
s=(R/'round64/test_wrapper.py').read_text().replace("R/'round64", "R/'round65").replace('round63/cached-complete-schumann-v2','round64/cached-complete-schumann').replace('round63/cached-complete-mendelssohn','round64/cached-complete-mendelssohn').replace('round63/actual-complete-satie','round64/actual-complete-satie').replace('disabled-pitch-preserving-reflow','disabled-source-symbol-ownership').replace('disabled_reflow_exact_previous63_satie_bytes','disabled_symbol_ownership_exact_previous64_satie_bytes').replace('exact_round63_bytes','exact_round64_bytes').replace('all261_frozen_inputs_unchanged','all266_frozen_inputs_unchanged').replace('len(freeze)==261','len(freeze)==266').replace('len(f)==261','len(f)==266')
start=s.index("old=json.loads((R/'round63/stack-final-frozen.json')")
end=s.index('\n',start)
s=s[:start]+"old=json.loads((R/'round64/stack-final-frozen.json').read_text());check('previous260_other_inputs_unchanged',sum(Path(q['path']).name!='run_source_supported.py' and sha(q['path'])==q['sha256']for q in old)==260)"+s[end:]
s=s.replace("'two_owning_modules_equal_frozen_development',len(proto)==2", "'five_owning_modules_equal_frozen_development',len(proto)==5").replace('round65/assembled-development-v1','round65/assembled-development-v3')
s=s.replace("check('pitch_preserving_reflow_enabled',m['source_pitch_preserving_reflow_enabled'])", "check('source_symbol_ownership_enabled',m['source_symbol_ownership_enabled'])")
s=s.replace("not disabled['source_pitch_preserving_reflow_enabled']", "not disabled['source_symbol_ownership_enabled']")
(O/'test_wrapper.py').write_text(s)
print('Prepared266-input complete verifiers and wrapper controls')
