from pathlib import Path

R=Path(__file__).resolve().parents[1];O=R/'round67'
s=(R/'round66/verify_entrypoint.py').read_text().replace('len(frozen)==272','len(frozen)==273').replace('all272code_model_font_inputs_unchanged','all273code_model_font_inputs_unchanged').replace('round66/assembled-development-v3','round67/satie-verified-order-v1').replace('round65/cached-complete-schumann','round66/cached-complete-schumann').replace('round65/cached-complete-mendelssohn','round66/cached-complete-mendelssohn').replace('matches_development_or_previous65_xml','matches_development_or_previous66_xml')
s=s.replace("source_retained_chord_changes=[", "source_verified_tie_order_changes=m['source_verified_tie_order_changes'],source_retained_chord_changes=[")
(O/'verify_entrypoint.py').write_text(s)
s=(R/'round66/test_wrapper.py').read_text().replace("R/'round66", "R/'round67").replace('round65/cached-complete-schumann','round66/cached-complete-schumann').replace('round65/cached-complete-mendelssohn','round66/cached-complete-mendelssohn').replace('round65/actual-complete-satie','round66/actual-complete-satie').replace('disabled-retained-chord-union','disabled-verified-tie-order').replace('disabled_retained_union_exact_previous65_satie_bytes','disabled_tie_order_exact_previous66_satie_bytes').replace('exact_round65_bytes','exact_round66_bytes').replace('all272_frozen_inputs_unchanged','all273_frozen_inputs_unchanged').replace('len(freeze)==272','len(freeze)==273').replace('len(f)==272','len(f)==273')
start=s.index("old=json.loads((R/'round65/stack-final-frozen.json')");end=s.index('\n',start)
s=s[:start]+"old=json.loads((R/'round66/stack-final-frozen.json').read_text());check('previous271_other_inputs_unchanged',sum(Path(q['path']).name!='run_source_supported.py' and sha(q['path'])==q['sha256']for q in old)==271)"+s[end:]
s=s.replace("'six_owning_modules_equal_frozen_development',len(proto)==6", "'one_owning_module_equal_frozen_development',len(proto)==1").replace('round67/assembled-development-v3','round67/satie-verified-order-v1')
s=s.replace("check('source_retained_chord_union_enabled',m['source_retained_chord_union_enabled'])", "check('source_verified_tie_order_enabled',m['source_verified_tie_order_enabled'])").replace("not disabled['source_retained_chord_union_enabled']", "not disabled['source_verified_tie_order_enabled']")
(O/'test_wrapper.py').write_text(s)
print('Prepared273-input full entrypoint verification')
