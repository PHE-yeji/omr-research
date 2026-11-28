"""Isolate the full source proof for one residual existing pitch correction."""
from pathlib import Path

R = Path(__file__).resolve().parents[1]
O = R / 'round65'
s = (R / 'experimental/source_recovered_chord_clock.py').read_text()
s = s.replace('from source_recovered_role_inventory import read as inventory', 'from source_symbol_owned_role_inventory_v2 import read as inventory')
s = s.replace('from normalize_musicxml import key_alter', 'from normalize_musicxml import key_alter\nfrom source_legacy_glyph_ownership import read as source_signs')
s = s.replace('byhead=collections.defaultdict(list);valid=True', 'byhead=collections.defaultdict(list);valid=True;residual=[]')
s = s.replace("   if len(options)!=1:valid=False;break\n   byhead[options[0]['id']].append(i)", "   if not options:residual.append(i);continue\n   if len(options)!=1:valid=False;break\n   byhead[options[0]['id']].append(i)")
s = s.replace("  if not valid or len(model)!=len(baseline):continue\n  removed=[]", """  if not valid or len(model)!=len(baseline)or len(residual)>1:continue
  if residual:
   i=residual[0];n=base[i];point=n['token']['image_coordinates'];options=[r for r in rows if r['id']not in byhead and r['staff']==n['staff']and(r['value']['type'],r['value']['dots'])==(n['node'].findtext('type'),len(n['node'].findall('dot')))and abs(r['x']-point[0])<3*u and abs(r['head']['center'][1]-point[1])<6*u]
   if len(options)!=1 or n['node'].find('tie')is not None or n['node'].find('notations/tied')is not None:continue
   byhead[options[0]['id']].append(i)
  removed=[]""")
s = s.replace("new_pitch=[n[k]for k in ['step','alter','octave']])", "new_pitch=[r['step'],n['alter'],r['octave']])")
s = s.replace('needs_key=bool(missing)or not permit_pitch_preserving_reflow', 'needs_key=True')
s = s.replace('for si in sis if missing or not permit_pitch_preserving_reflow else []:', 'for si in sis:')
anchor = "  for r in missing:\n   attack="
insert = """  explicit=source_signs(g,[{'measure':mi,'heads':[{'head_id':i,'center':r['head']['center'],'staff':r['staff']}for i,r in enumerate(rows)]}],u,{i:lb['x']+.15*u for i,r in enumerate(rows)})
  for j,r in enumerate(rows):
   key=keys[int(r['staff'])-1];sign=explicit.get(j)
   if sign is not None:
    if sign.get('cancellation_prefix_glyphs'):valid=False;break
    alter=sign['alter'];proof={'source_key':key,'explicit_source_sign':sign}
   else:
    prior=[q for q in rows if q['id']!=r['id']and q['staff']==r['staff']and(q['step'],q['octave'])==(r['step'],r['octave'])and F(q['onset'])<F(r['onset'])]
    if prior:valid=False;break
    absent=exclude_sign(g,r['head'],seg['staffs'][r['staff_index']],u,lb['x'],rows)
    if absent is None or not absent['accepted']:valid=False;break
    alter=key_alter(r['step'],key['fifths']);proof={'source_key':key,'all_supported_source_signs_excluded':absent,'no_prior_source_same_pitch_attack':True}
   r.update(new_pitch=[r['step'],alter,r['octave']],pitch_proof=proof)
   if 'source_note'in r and r['new_pitch']!=[r['source_note'][k]for k in ['step','alter','octave']]:
    n=now[r['ordinal']]
    if n['node'].find('tie')is not None or n['node'].find('notations/tied')is not None:valid=False;break
  if not valid:continue
  for r in missing:
   attack="""
assert s.count(anchor)==1
s=s.replace(anchor,insert)
# Missing pitches already have complete explicit-or-exclusion proof above.
old="""   absent=exclude_sign(g,r['head'],seg['staffs'][r['staff_index']],u,lb['x'],rows)
   if absent is None or not absent['accepted']:valid=False;break
   r.update(ordinal=None,source_note=None,new_pitch=[r['step'],key_alter(r['step'],keys[int(r['staff'])-1]['fifths']),r['octave']],pitch_proof={'source_key':keys[int(r['staff'])-1],'all_supported_source_signs_excluded':absent,'no_prior_source_same_pitch_attack':True,'existing_chord_peer_ids':[q['id']for q in peers]})"""
assert s.count(old)==1
s=s.replace(old,"   r.update(ordinal=None,source_note=None);r['pitch_proof']['existing_chord_peer_ids']=[q['id']for q in peers]")
s=s.replace("  if not missing and not removed and not any(any(r[k]!=r['source_note'][k]for k in ['onset','voice','staff'])for r in rows):continue", "  if not missing and not removed and not any(r['new_pitch']!=[r['source_note'][k]for k in ['step','alter','octave']]or any(r[k]!=r['source_note'][k]for k in ['onset','voice','staff'])for r in rows):continue")
s=s.replace('  if not missing and not pitch_preserved:continue', '  # Source-proved retained pitch corrections are explicit in every row.')
s=s.replace("'header_key_proof_required_for_any_new_pitch':bool(missing)", "'header_key_proof_required_for_any_new_pitch':True")
(O/'source_symbol_owned_chord_clock.py').write_text(s)

s=(R/'experimental/source_recovered_chord_export.py').read_text().replace('from source_recovered_chord_clock import plan as replan','from source_symbol_owned_chord_clock import plan as replan')
(O/'source_symbol_owned_chord_export.py').write_text(s)
s=(R/'round64/development.py').read_text().replace("R/'round64'","R/'round65'").replace('from source_recovered_chord_clock import plan','from source_symbol_owned_chord_clock import plan').replace('from source_recovered_chord_export import apply','from source_symbol_owned_chord_export import apply').replace("R/'round63/actual-complete-satie/manifest.json'","R/'round64/actual-complete-satie/manifest.json'")
(O/'development.py').write_text(s)
print('Prepared pitch proof prototype; no owning input changed')
