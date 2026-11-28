"""Restore an actual short staff-grid prefix without copying the other staff's y.

Both independent original samples remain. Missing samples require all five
actual source strokes, local continuity and spacing as in the baseline hook.
"""
import copy,numpy as np
from source_staff_prefix import read as prove

def extend(gray,segmentation):
    seg=copy.deepcopy(segmentation);changes=[];review=[]
    for pair in range(0,len(seg['staffs'])-1,2):
        staffpair=seg['staffs'][pair:pair+2];bounds=[(min(p['source_lines'][0][0]for p in s['points']),max(p['source_lines'][0][0]for p in s['points']))for s in staffpair];starts=[b[0]for b in bounds];u=float(np.median([np.mean(np.diff([v[1]for v in s['points'][0]['source_lines']]))for s in staffpair]))
        if abs(starts[0]-starts[1])<2*u or abs(bounds[0][1]-bounds[1][1])>2*u:continue
        short=0 if starts[0]>starts[1]else 1;long=1-short;s=staffpair[short];proof=prove(gray,starts[short],starts[long],[v[1]for v in s['points'][0]['source_lines']],u)
        if proof is None:review.append({'staff_index':pair+short,'reason':'all_five_source_prefix_strokes_not_proved'});continue
        stations=[p['source_lines'][0][0]for p in staffpair[long]['points']if p['source_lines'][0][0]<starts[short]];added=[]
        for x in stations:
            p=copy.deepcopy(s['points'][0]);p['source_lines']=[[x,y]for y in proof['actual_lines']];added.append(p)
        s['points']=added+s['points'];changes.append({'staff_index':pair+short,'old_start':starts[short],'new_start':starts[long],'added_samples':len(added),'proof':proof,'both_original_staff_samples_retained':True})
    return seg,{'changes':changes,'review':review,'reference_used':False}
