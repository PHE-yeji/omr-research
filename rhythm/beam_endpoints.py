"""Reject rail contacts where a stem demonstrably continues through the rail.

Slurs and staff extensions can look like thick beam hypotheses. They are
not that head's beam when the same stem runs far beyond them. Re-read source
pixels; preserve ordinary multi-beam stacks by starting beyond1.2 spaces.
"""
import copy
import cv2,numpy as np
from beam_graph import runs
from beam_groups import stroke_stack

def continuation(gray,h,unit):
    x=float(h['stem_x']);y=float(h['beam_y']);hy=h['head_center'][1]
    direction=1 if y>hy else -1;rows=[]
    stack=stroke_stack(gray,x,y,y,unit)
    # The outer rail of a genuine multi-beam stack is the stem's endpoint.
    # Sampling past an inner rail would wrongly reject a valid short value.
    if stack['strokes']:
        outer=max(s['end']for s in stack['strokes'])if direction>0 else min(s['start']for s in stack['strokes'])
        if abs(outer-y)<3.5*unit:y=float(outer)
    for d in np.linspace(1.2,2.5,round(1.3*unit)+1):
        yy=round(y+direction*d*unit)
        if not 0<=yy<gray.shape[0]:rows.append(False);continue
        xx=round(x);rows.append(bool(np.any(gray[yy,max(0,xx-2):min(gray.shape[1],xx+3)]<190)))
    fraction=float(np.mean(rows))
    return {'continued_ink_fraction_beyond_rail':fraction,'sample_from_spaces':1.2,'sample_to_spaces':2.5,
        'reject':fraction>.88,'actual_source_pixels':True}

def refine(image,graph):
    gray=cv2.imread(str(image),0)if not isinstance(image,np.ndarray)else image
    result=copy.deepcopy(graph);rejected=[]
    for b in result['beams']:
        # This pass owns dense, long source rails. Short beams and isolated
        # stems stay under the established detector and its own checks.
        if b['x_end']-b['x_start']<20*graph['unit']or b['attack_count']<12:continue
        attacks=[]
        for a in b['attacks']:
            hh=[]
            for h in a['heads']:
                proof=continuation(gray,h,graph['unit']);h['free_endpoint_evidence']=proof
                if proof['reject']:rejected.append({'beam_id':b['id'],'head_id':h['head_id'],'evidence':proof})
                else:hh.append(h)
            if hh:attacks.append({**a,'heads':hh,'head_ids':[h['head_id']for h in hh],
                'stem_x':float(np.mean([h['stem_x']for h in hh]))})
        b.update(attacks=attacks,attack_count=len(attacks),heads=sum(len(a['head_ids'])for a in attacks))
    result['rejected_through_stem_contacts']=rejected
    return result

def recover_long_stems(image,graph,segmentation):
    """Extend only existing actual rails to heads with demonstrable long stems.

    Original detector's15-space cap is too short for two simultaneous lines
    crossing both staves. No head count or pitch pattern is used here.
    """
    gray=cv2.imread(str(image),0)if not isinstance(image,np.ndarray)else image
    result=refine(gray,graph);unit=graph['unit'];added=[]
    for b in result['beams']:
        existing={h for a in b['attacks']for h in a['head_ids']};members=[h for a in b['attacks']for h in a['heads']]
        # A real beam is already supported by at least4 terminated stems;
        # through-stem staff extensions/slurs fail this prerequisite.
        if len(members)<12 or b['x_end']-b['x_start']<20*unit:continue
        for hi,head in enumerate(segmentation['heads']):
            if hi in existing:continue
            hx,hy=head['center']
            if not b['x_start']-.4*unit<=hx<=b['x_end']+.4*unit:continue
            by=b['slope']*hx+b['intercept'];distance=by-hy
            if not 15*unit<abs(distance)<=32*unit:continue
            core=gray[max(0,round(hy-.2*unit)):round(hy+.2*unit)+1,max(0,round(hx-.3*unit)):round(hx+.3*unit)+1]
            if not core.size or np.mean(core<170)<.5:continue
            candidates=[];direction=1 if distance<0 else-1
            for sx in range(max(1,round(hx-.85*unit)),min(gray.shape[1]-1,round(hx+.85*unit)+1)):
                if (sx-hx)*direction<.2*unit:continue
                for delta in np.linspace(-.8*unit,.8*unit,13):
                    ex=sx+delta;by=b['slope']*ex+b['intercept']
                    # A candidate that runs through another segmented head
                    # borrows that head's stem. Long-stem recovery is limited
                    # to independently owned single-head contacts; chords
                    # remain with the ordinary detector.
                    passes_head=False
                    for oi,other in enumerate(segmentation['heads']):
                        if oi==hi:continue
                        ox,oy=other['center']
                        if not min(by,hy)+unit<oy<max(by,hy)-unit:continue
                        px=sx+(oy-hy)*(ex-sx)/(by-hy)
                        if abs(px-ox)<.45*unit:passes_head=True;break
                    if passes_head:continue
                    yy=np.arange(max(0,round(min(by,hy))),min(gray.shape[0],round(max(by,hy))+1))
                    xx=np.rint(sx+(yy-hy)*(ex-sx)/(by-hy)).astype(int);xx=np.clip(xx,1,gray.shape[1]-2)
                    path=(gray[yy,xx-1]<200)|(gray[yy,xx]<200)|(gray[yy,xx+1]<200)
                    support=float(np.mean(path))if path.size else 0
                    # Long worn scan stems accumulate small breaks. Retain
                    # the actual path fraction and longest white break, plus
                    # require ink at both contact ends independently.
                    gap=max([end-start for start,end in runs(~path)]or[0])
                    edge=max(3,round(.7*unit))
                    if support<.80 or gap>.8*unit or min(float(path[:edge].mean()),float(path[-edge:].mean()))<.75:continue
                    h={'head_id':hi,'head_center':head['center'],'stem_x':float(ex),'head_contact_x':float(sx),
                       'beam_y':float(by),'stem_direction':'up'if distance<0 else'down','stem_support':support,
                       'long_stem_length_spaces':abs(by-hy)/unit,'actual_source_path':True,
                       'longest_source_white_break_spaces':gap/unit,
                       'source_rail_end_contact_fraction':float(path[:edge].mean()),'source_head_end_contact_fraction':float(path[-edge:].mean())}
                    proof=continuation(gray,h,unit)
                    if proof['reject']:continue
                    h['free_endpoint_evidence']=proof
                    candidates.append((support-.015*abs(delta)/unit-.005*abs(sx-hx)/unit,h))
            if candidates:
                _,h=max(candidates,key=lambda p:p[0]);members.append(h);added.append({'beam_id':b['id'],**h})
        attacks=[]
        for h in sorted(members,key=lambda h:h['stem_x']):
            if not attacks or h['stem_x']-np.mean([h['stem_x']for h in attacks[-1]])>.5*unit:attacks.append([])
            attacks[-1].append(h)
        b.update(attacks=[{'stem_x':float(np.mean([h['stem_x']for h in hh])),'head_ids':[h['head_id']for h in hh],'heads':hh}for hh in attacks],
                 attack_count=len(attacks),heads=len(members))
    result['recovered_actual_long_stems']=added
    return result
