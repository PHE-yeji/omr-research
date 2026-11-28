"""Independent retained-proposal union and complete dot ownership prototype."""
from pathlib import Path

R=Path(__file__).resolve().parents[1];O=R/'round66'
s=(R/'round65/research_chord_dot_ownership.py').read_text().split("if __name__=='__main__':")[0]
(O/'source_complete_chord_dots.py').write_text(s)
s=(R/'experimental/source_owned_hollow_cluster.py').read_text().replace('from octave_lines import staff_lines','from octave_lines import staff_lines\nfrom source_complete_chord_dots import read as complete_dots')
old=" if any(b['dots']is None for b in bodies)or len({len(b['dots'])for b in bodies})!=1:return fail('source_dot_values_conflict')"
new=""" dotproof=complete_dots(gray,bodies,staff,u)
 if not dotproof['accepted']:return fail('source_dot_values_conflict',complete_dot_inventory=dotproof)
 for body,dots in zip(bodies,dotproof['assignments']):body['dots']=dots;body['complete_dot_inventory']=dotproof"""
assert s.count(old)==1;s=s.replace(old,new)
s=s[:s.index('\ndef augment(')]
(O/'source_complete_hollow_reader.py').write_text(s)
s=(R/'experimental/source_owned_chord_inventory.py').read_text().replace('from source_owned_hollow_cluster import augment as recover','from source_retained_hollow_clusters import augment as recover')
(O/'source_complete_retained_inventory.py').write_text(s)
s=(R/'experimental/source_owned_chord_pitch.py').read_text().replace('from source_owned_chord_inventory import read as inventory','from source_complete_retained_inventory import read as inventory\nfrom source_retained_hollow_clusters import candidate_points')
s=s.replace(" if not rawseg.get('mask_core_recovery',{}).get('removed_invalid_heads'):return result()\n",'')
old=" search=[q['head']['center']for q in rawseg['mask_core_recovery']['removed_invalid_heads']];source=inventory(g,seg,tt,u,search_points=search);rests=rest_events(root)"
new=" search=candidate_points(seg,u);\n if not search:return result()\n source=inventory(g,seg,tt,u,search_points=search);rests=rest_events(root)"
assert s.count(old)==1;s=s.replace(old,new)
(O/'source_complete_retained_pitch.py').write_text(s)
s=(R/'experimental/source_owned_chord_export.py').read_text().replace('from source_owned_chord_pitch import plan as replan','from source_complete_retained_pitch import plan as replan')
(O/'source_complete_retained_export.py').write_text(s)
print('Prepared six isolated source modules')
