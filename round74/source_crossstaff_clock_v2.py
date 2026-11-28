"""Veto ordinary beam clocks when source ink supports a tuplet numeral.

Both outer beam sides compete, since a cross-staff group has mixed stem
directions. The numeral is read from generic glyph shapes, never attack count.
"""
import copy
import sys
from pathlib import Path
import cv2
from source_crossstaff_clock import plan as ordinary

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from tuplet_digits import detect

def plan(case,candidate,segmentation,gray=None):
    p=ordinary(case,candidate,segmentation,gray=gray)
    source=cv2.imread(str(Path(case)/'source.png'),0)if gray is None else gray
    retained=[];cache={}
    for proposal in p['proposals']:
        hits=[]
        for group in proposal['source_beams']:
            crop=group['crop'];key=(tuple(crop),tuple(group['source_head_ids']))
            if key not in cache:
                xa,ya,xb,yb=crop;image=source[ya:yb,xa:xb]
                beam=group['source_rail_and_contacts']['beam'];unit=group['source_rail_and_contacts']['complete_rail_proof']['actual_rails'][0]['unit']
                found=[]
                for direction in ['up','down']:
                    b=copy.deepcopy(beam)
                    for attack in b['attacks']:
                        for h in attack['heads']:h['stem_direction']=direction
                    found.extend(r for r in detect(image,{'beams':[b],'unit':unit})if r['classification'].get('accepted'))
                cache[key]=found
            hits.extend(cache[key])
        if hits:
            p['review'].append({'part':proposal['part'],'measure':proposal['measure'],
                'system':proposal['system'],'reason':'actual_source_tuplet_numeral_requires_separate_clock',
                'actual_source_numeric_proofs':hits,'ordinary_clock_withheld':True})
        else:
            proposal['source_tuplet_numeral_veto_checked_both_beam_sides']=True
            proposal['absence_of_unrecognized_tuplets_certified']=False
            retained.append(proposal)
    p['proposals']=retained
    p['source_numeric_veto_applied']=True
    return p
