from pathlib import Path

R=Path(__file__).resolve().parents[1];O=R/'round66'
s=(R/'round65/test_pitch_export_v2.py').read_text().replace("R/'round65'","R/'round66'").replace('round65/pitch-export-controls-v2','round66/pitch-export-controls-v1').replace('source_symbol_owned_chord_clock_v3','source_complete_retained_pitch').replace('source_symbol_owned_chord_export_v3','source_complete_retained_export').replace('round64/actual-complete-satie','round65/actual-complete-satie').replace('round65/page2-development-v3','round66/page2-development-v3').replace("==[3]","==[2]").replace("[17]['node']","[11]['node']")
old="forged('forged_sign_exclusion_veto',lambda q:q['proposals'][0]['source_rows'][changed]['pitch_proof']['all_supported_source_signs_excluded'].__setitem__('accepted',True if not q['proposals'][0]['source_rows'][changed]['pitch_proof']['all_supported_source_signs_excluded']['accepted']else False))"
assert s.count(old)==1;s=s.replace(old,"forged('forged_explicit_natural_alter_veto',lambda q:q['proposals'][0]['source_rows'][changed]['pitch_proof']['explicit_source_sign'].__setitem__('alter',99))")
old="forged('forged_owned_symbol_veto',lambda q:q['proposals'][0]['source_rows'][changed]['pitch_proof']['all_supported_source_signs_excluded']['positively_owned_pixel_exclusions']['independently_owned_actual_accidental_symbols'][0]['glyph'].__setitem__('box',[1,2,3,4]))"
assert s.count(old)==1;s=s.replace(old,"forged('forged_natural_symbol_veto',lambda q:q['proposals'][0]['source_rows'][changed]['pitch_proof']['explicit_source_sign']['glyph'].__setitem__('box',[1,2,3,4]))")
s=s.replace("check('original_candidate_bytes_preserved',candidate.read_bytes()==original)","""check('original_candidate_bytes_preserved',candidate.read_bytes()==original)
im=g.copy();sign=p['proposals'][0]['source_rows'][changed]['pitch_proof']['explicit_source_sign']['glyph'];x,y,w,h=sign['box'];im[y:y+h,x:x+w]=255;image=O/'erased-required-natural.png';cv2.imwrite(str(image),im);np=planner.plan(**{**args,'image':image},candidate=candidate);check('erased_required_natural_never_forces_old_natural',not np['proposals'])
stored=json.loads(json.dumps(p));target=O/'persisted-plan.musicxml';audit=exporter.apply(stored,candidate,target);check('persisted_plan_replays_exact_source',target.read_bytes()==(R/'round66/page2-development-v3.musicxml').read_bytes()and len(audit['changes'])==1)
""")
(O/'test_export.py').write_text(s)
s=(R/'round65/regress.py').read_text().replace("R/'round65'","R/'round66'").replace('round65/prior-regression-','round66/prior-regression-').replace('from source_symbol_owned_chord_clock_v3 import plan','from source_complete_retained_pitch import plan')
(O/'regress.py').write_text(s)
s=(R/'round65/verify_render.py').read_text().replace("O=R/'round65'","O=R/'round66'").replace('rendered-symbol-owned','rendered-complete-retained').replace('mi not in [47]','mi not in [46]')
(O/'verify_render.py').write_text(s)
s=(R/'round65/render_actual_measures.cjs').read_text().replace('rendered-symbol-owned-','rendered-complete-retained-')
(O/'render_actual_measures.cjs').write_text(s)
print('Prepared export, regression and render controls')
