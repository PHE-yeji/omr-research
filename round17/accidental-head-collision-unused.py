"""Reject an accidental proposal made entirely from another owned notehead."""
from accidental_shapes import candidates

def read(gray,head,heads,unit,left,proposed):
    cc=candidates(gray,head['center'],unit,left)
    matching=[c for c in cc if c['classification']['kind']==proposed]
    if not matching:return None
    collisions=[]
    for c in matching:
        x,y,w,h=c['box'];owners=[]
        for hi,other in enumerate(heads):
            if hi==head['head_id']:continue
            hx,hy=other['center']
            # A clipped neighboring head can survive the prior-head boundary
            # as a compact accidental-like blob. Its center and actual body
            # still occupy this component; a separate sign does not.
            if x-.25*unit<=hx<=x+w+.25*unit and y-.2*unit<=hy<=y+h+.2*unit and w<1.5*unit and h<1.4*unit:
                owners.append(hi)
        if not owners:return None
        collisions.append({'component':c,'source_head_owners':owners})
    # Never veto a separate strong, correctly aligned accidental component.
    if any(c['classification']['distance']<.6 and c['classification']['margin']>.6 for c in cc):return None
    return {'reason':'proposed_accidental_component_is_another_source_notehead','collisions':collisions,'reference_used':False}
