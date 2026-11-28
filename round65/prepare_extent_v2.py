"""Prototype complete fitted-envelope coverage and attachment coordinates."""
from pathlib import Path

R = Path(__file__).resolve().parents[1]
O = R / 'round65'
s = (O / 'source_symbol_owned_hollow_cluster.py').read_text()
old = "if abs((ys[0]+ys[-1])/2-y)>.3*u or ys[-1]-ys[0]<.65*h:return fail('original_cluster_vertical_extent_not_explained')"
new = "if abs((ys[0]+ys[-1])/2-y)>.3*u or min(q['head']['center'][1]-q['head']['size'][1]/2 for q in bodies)>y-h/2+.15*u or max(q['head']['center'][1]+q['head']['size'][1]/2 for q in bodies)<y+h/2-.15*u:return fail('original_cluster_vertical_extent_not_explained')"
assert s.count(old) == 1
s = s.replace(old, new)
(O / 'source_symbol_owned_hollow_cluster_v2.py').write_text(s)

s = (O / 'source_symbol_owned_role_inventory.py').read_text()
s = s.replace('from source_symbol_owned_hollow_cluster import augment as recover', 'from source_symbol_owned_hollow_cluster_v2 import augment as recover')
s = s.replace('from source_backbone_values import stem', 'from source_extended_stem import stem')
old = "[s for up in[True,False]if(s:=stem(g,h,u,up))is not None]"
new = "[s for up in[True,False]if(s:=stem(g,{'center':shape['center'],'size':shape['size']},u,up))is not None]"
assert s.count(old) == 1
s = s.replace(old, new)
(O / 'source_symbol_owned_role_inventory_v2.py').write_text(s)

s = (O / 'probe_domain.py').read_text().replace('from source_symbol_owned_hollow_cluster import read', 'from source_symbol_owned_hollow_cluster_v2 import read').replace('domain-probe-v1.json','domain-probe-v2.json')
(O / 'probe_domain_v2.py').write_text(s)
s = (O / 'probe_inventory.py').read_text().replace('from source_symbol_owned_role_inventory import read', 'from source_symbol_owned_role_inventory_v2 import read').replace('inventory-v1.json','inventory-v2.json')
(O / 'probe_inventory_v2.py').write_text(s)
print('Prepared isolated v2; original owning261 unchanged')
