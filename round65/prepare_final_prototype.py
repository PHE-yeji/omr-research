from pathlib import Path

R=Path(__file__).resolve().parents[1];O=R/'round65'
names={
 'source_symbol_owned_hollow_cluster_v2':'source_owned_hollow_cluster',
 'source_symbol_owned_role_inventory_v2':'source_owned_chord_inventory',
 'source_symbol_owned_sign_exclusion':'source_owned_accidental_exclusion',
 'source_symbol_owned_chord_clock_v3':'source_owned_chord_pitch',
 'source_symbol_owned_chord_export_v3':'source_owned_chord_export',
}
for old,new in names.items():
 p=O/(new+'.py');assert not p.exists();s=(O/(old+'.py')).read_text()
 for source,target in names.items():s=s.replace(source,target)
 p.write_text(s)
s=(O/'development_v3.py').read_text().replace('-v3','-v4')
for old,new in names.items():s=s.replace(old,new)
(O/'development_v4.py').write_text(s)
print('Prepared final five-module independent bundle')
