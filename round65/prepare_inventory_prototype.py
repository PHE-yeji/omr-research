from pathlib import Path

R = Path(__file__).resolve().parents[1]
O = R / 'round65'
s = (R / 'experimental/source_recovered_role_inventory.py').read_text()
s = s.replace('from source_hollow_cluster_recovery import augment as recover', 'from source_symbol_owned_hollow_cluster import augment as recover')
(O / 'source_symbol_owned_role_inventory.py').write_text(s)
print('Prepared independent inventory prototype')
