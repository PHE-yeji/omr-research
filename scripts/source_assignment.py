"""One-to-one matching of recognized symbols to independently segmented heads.

Use actual pitch geometry and broad attention neighborhoods, not an independent
nearest-head choice for every note. Dummy assignments preserve missing evidence.
An alternative optimum is evaluated per edge to expose ambiguous assignments.
"""
from collections import defaultdict,deque
import numpy as np
from scipy.optimize import linear_sum_assignment
from octave_lines import staff_lines

def head_spans(point,staff_index,spans):
    x,y=point;result=[]
    for si,span in enumerate(spans):
        if not span['confirmed'] or span['staff_index']!=staff_index:continue
        unit=span['unit']
        if not span['x_start']-.5*unit<=x<=span['x_end']+.35*unit:continue
        line_y=span['slope']*x+span['intercept']
        if span['direction']==1 and y<=line_y+.3*unit:continue
        if span['direction']==-1 and y>=line_y-.3*unit:continue
        result.append(si)
    return result

def assign(notes,segmentation,spans,gray,staves_per_system,part_offsets,position):
    staffs=segmentation['staffs'];heads=segmentation['heads']
    edges={};head_rows=defaultdict(list);contexts={};cache={}
    for ni,n in enumerate(notes):
        point=n['token'].get('image_coordinates')
        if point is None:continue
        x,y=point;slot=part_offsets[n['part']]+int(n['staff'])-1
        candidates=[i for i in range(len(staffs)) if i%staves_per_system==slot]
        if not candidates:continue
        staff_index=min(candidates,key=lambda i:abs(np.mean(staff_lines(staffs[i],x))-y))
        staff=staffs[staff_index];ys=staff_lines(staff,x);unit=(ys[-1]-ys[0])/4
        contexts[ni]={'staff_index':staff_index,'unit':unit}
        predicted=n['octave']*7+'CDEFGAB'.index(n['step'])
        choices={}
        for hi,head in enumerate(heads):
            hx,hy=head['center'];dx=(hx-x)/unit;dy=(hy-y)/unit
            if abs(dx)>5 or abs(dy)>6:continue
            if hy<ys[0]-12*unit or hy>ys[-1]+9*unit:continue
            key=(hi,staff_index,n['clef'])
            if key not in cache:cache[key]=position(head,staff,n['clef'],gray)
            wi=cache[key]
            if wi is None:continue
            raw=wi[2]
            scopes=head_spans(head['center'],staff_index,spans)
            shifts={0}
            if len(scopes)==1:shifts.add(7*spans[scopes[0]]['octaves'])
            possibilities=[(abs(raw-(predicted-shift)),predicted-shift,shift) for shift in shifts]
            residual,written,shift=min(possibilities)
            if residual>.65:continue
            cost=dx*dx+.2*dy*dy+2*residual*residual
            if cost>=30:continue
            choices[hi]={'cost':float(cost),'written_index':written,'raw_index':raw,
                         'geometry_residual':float(residual),'head':head,'head_id':hi,
                         'staff_index':staff_index,'span_indices':scopes,'inferred_existing_shift':shift}
            head_rows[hi].append(ni)
        edges[ni]=choices
    # Solve connected components of the sparse candidate graph independently.
    result={};remaining={i for i,v in edges.items() if v}
    while remaining:
        start=min(remaining);rows={start};cols=set();queue=deque([start])
        while queue:
            ni=queue.popleft()
            for hi in edges[ni]:
                if hi in cols:continue
                cols.add(hi)
                for other in head_rows[hi]:
                    if other not in rows:rows.add(other);queue.append(other)
        remaining-=rows;rr=sorted(rows);cc=sorted(cols);column={v:i for i,v in enumerate(cc)}
        matrix=np.full((len(rr),len(cc)+len(rr)),1e6)
        for i,ni in enumerate(rr):
            matrix[i,len(cc)+i]=30
            for hi,e in edges[ni].items():matrix[i,column[hi]]=e['cost']
        row_ids,col_ids=linear_sum_assignment(matrix)
        total=float(matrix[row_ids,col_ids].sum())
        for i,j in zip(row_ids,col_ids):
            ni=rr[i]
            if j>=len(cc):continue
            original=matrix[i,j];matrix[i,j]=1e6
            ar,ac=linear_sum_assignment(matrix);margin=float(matrix[ar,ac].sum()-total)
            matrix[i,j]=original
            result[ni]={**edges[ni][cc[j]],'assignment_margin':margin,
                        'assignment_ambiguous':margin<.25,'component_notes':len(rr),'component_heads':len(cc)}
    # A model-attention optimum is not enough if it reverses the written
    # reading order by more than one space. Keep such conflicts explicit.
    ordered=defaultdict(list)
    for ni,record in result.items():
        n=notes[ni];ordered[(n['part'],record['staff_index'])].append((n['token']['token_index'],ni,record))
    for group in ordered.values():
        group.sort()
        for (_,ai,a),(_,bi,b) in zip(group,group[1:]):
            if a['head']['center'][0]>b['head']['center'][0]+contexts[ai]['unit']:
                a['reading_order_conflict']=True;b['reading_order_conflict']=True
    return result,contexts
