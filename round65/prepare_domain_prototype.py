"""Create an isolated prototype; never modify the frozen owning modules."""
from pathlib import Path

R = Path(__file__).resolve().parents[1]
O = R / 'round65'
target = O / 'source_symbol_owned_hollow_cluster.py'
assert not target.exists()
s = (R / 'experimental/source_hollow_cluster_recovery.py').read_text()
s = s.replace('from octave_lines import staff_lines', '''from octave_lines import staff_lines
from source_legacy_accidental_shapes import candidates as accidental_candidates


def contained(inner, outer):
 x,y,w,h=inner;a,b,ww,hh=outer
 return a<=x and b<=y and x+w<=a+ww and y+h<=b+hh


def disjoint(a,b):
 return a[0]+a[2]<=b[0]or b[0]+b[2]<=a[0]or a[1]+a[3]<=b[1]or b[1]+b[3]<=a[1]


def external_symbol_owner(gray,hole,bodies,claim,u):
 # A bounding search window is not a symbol claim. An external white region
 # needs one complete positive source glyph, wholly outside the head claim.
 # Recompute from current pixels; neither decoded accidentals nor old proof
 # boxes are accepted as owners.
 owners={}
 for body in bodies:
  for q in accidental_candidates(gray,body['head']['center'],u):
   c=q['classification'];box=q['box']
   if c['distance']<.6 and c['margin']>.6 and contained(hole['box'],box)and disjoint(box,claim):
    owners[tuple(box)]=q
 if len(owners)!=1:return None
 return {'hole':hole,'positive_source_symbol':next(iter(owners.values())),
         'entire_hole_box_inside_symbol':True,'entire_symbol_disjoint_from_head_ink_claim':True,
         'current_source_pixels_remeasured':True,'reference_used':False}
''')
s = s.replace(' for hole in holes:\n', ' external_owners=[]\n for hole in holes:\n')
old = "  if not any(abs(cx-q['head']['center'][0])<.7*u and abs(cy-q['head']['center'][1])<.65*u for q in bodies):return fail('unowned_enclosed_component_in_cluster')"
new = """  if not any(abs(cx-q['head']['center'][0])<.7*u and abs(cy-q['head']['center'][1])<.65*u for q in bodies):
   owner=external_symbol_owner(gray,hole,bodies,[left,top,right-left,bottom-top],u)
   if owner is None:return fail('unowned_enclosed_component_in_cluster',unowned_hole=hole,audit_box=[left,top,right-left,bottom-top])
   external_owners.append(owner)"""
assert s.count(old) == 1
s = s.replace(old, new)
s = s.replace("'source_original_blob':blob,", "'source_original_blob':blob,'external_white_component_owners':external_owners,")
target.write_text(s)
print(target)
