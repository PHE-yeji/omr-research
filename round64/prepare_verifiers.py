from pathlib import Path

R = Path(__file__).resolve().parents[1]
O = R / 'round64'
s = (R / 'round63/verify_entrypoint.py').read_text()
s = s.replace("round63/assembled-development-v6", "round64/assembled-development-v1")
s = s.replace("round62/cached-complete-schumann", "round63/cached-complete-schumann-v2")
s = s.replace("round62/cached-complete-mendelssohn", "round63/cached-complete-mendelssohn")
s = s.replace('matches_development_or_previous62_xml', 'matches_development_or_previous63_xml')
(O / 'verify_entrypoint.py').write_text(s)

s = (R / 'round63/test_wrapper.py').read_text()
s = s.replace("R/'round63", "R/'round64")
s = s.replace("round62/cached-complete-schumann", "round63/cached-complete-schumann-v2")
s = s.replace("round62/cached-complete-mendelssohn", "round63/cached-complete-mendelssohn")
s = s.replace("round62/actual-complete-satie", "round63/actual-complete-satie")
s = s.replace("cached-complete-schumann-v2", "cached-complete-schumann")
# The new output has no v2 suffix; the old comparison still does.
s = s.replace("round63/cached-complete-schumann'", "round63/cached-complete-schumann-v2'")
s = s.replace('disabled-recovered-chord', 'disabled-pitch-preserving-reflow')
s = s.replace('disabled_document_volta_exact_previous62_satie_bytes', 'disabled_reflow_exact_previous63_satie_bytes')
s = s.replace('exact_round61_bytes', 'exact_round63_bytes')
s = s.replace("old=json.loads((R/'round62/stack-final-frozen.json').read_text());check('previous254_except_wrapper_unchanged',sum(Path(q['path']).name!='run_source_supported.py'and sha(q['path'])==q['sha256']for q in old)==254)", "old=json.loads((R/'round63/stack-final-frozen.json').read_text());changed={'run_source_supported.py','source_recovered_chord_clock.py','source_recovered_chord_export.py'};check('previous258_other_inputs_unchanged',sum(Path(q['path']).name not in changed and sha(q['path'])==q['sha256']for q in old)==258)")
s = s.replace("'six_owning_modules_equal_frozen_development',len(proto)==6", "'two_owning_modules_equal_frozen_development',len(proto)==2")
s = s.replace("round63/assembled-development-v6", "round64/assembled-development-v1")
# Previous broad replacement put the old assembly under round64 too.
s = s.replace("round64/assembled-development-v6", "round64/assembled-development-v1")
s = s.replace("check('document_only_added_expected_close'", "check('pitch_preserving_reflow_enabled',m['source_pitch_preserving_reflow_enabled']);disabled=json.loads((R/'round64/disabled-pitch-preserving-reflow/manifest.json').read_text());check('disabled_option_persisted',not disabled['source_pitch_preserving_reflow_enabled']);check('document_only_added_expected_close'")
assert 'previous258_other_inputs_unchanged' in s
assert 'len(proto)==2' in s
(O / 'test_wrapper.py').write_text(s)
print('Prepared verifier and wrapper controls; no final jobs evaluated yet.')
