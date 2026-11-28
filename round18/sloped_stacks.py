"""Read actual sloped beam stacks in a rail-aligned coordinate frame."""
import cv2,numpy as np
from beam_graph import runs,physical_line

def read(gray,x,rail_y,slope,unit):
    rows=[];radius=round(2.5*unit);ys=np.arange(round(rail_y)-radius,round(rail_y)+radius+1)
    for side in [-1,1]:
        offsets=np.arange(round(.28*unit),round(.95*unit)+1)*side
        xx=np.tile(x+offsets,(len(ys),1)).astype(np.float32)
        yy=(ys[:,None]+slope*offsets[None,:]+np.zeros_like(xx)).astype(np.float32)
        pixels=cv2.remap(gray,xx,yy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=255)
        mask=np.mean(pixels<130,axis=1)>=.72
        stripes=[{'y':float(ys[0]+(a+b-1)/2),'start':int(ys[0]+a),'end':int(ys[0]+b),'thickness':b-a}for a,b in runs(mask)if .22*unit<=b-a<=.85*unit]
        groups=[]
        for s in stripes:
            if not groups or s['start']-groups[-1][-1]['end']>.65*unit:groups.append([])
            groups[-1].append(s)
        for group in groups:
            if not any(abs(s['y']-rail_y)<.45*unit for s in group):continue
            rows.append({'count':len(group),'strokes':group,'sample_side':side,'source_x':float(x),'slope':float(slope),'basis':'actual_sloped_rail_aligned_sample'})
    return max(rows,key=lambda r:r['count'])if rows else {'count':0,'strokes':[]}

def refine(gray,beam,unit):
    """Fit distinct continuous rails from actual stem-neighborhood stacks."""
    aa=sorted(beam['attacks'],key=lambda a:a['stem_x']);initial=[]
    for a in aa:
        x=a['stem_x'];r=read(gray,x,beam['slope']*x+beam['intercept'],beam['slope'],unit)
        initial.append(r)
    counts={r['count']for r in initial}
    if len(counts)!=1 or next(iter(counts))<2:return None
    count=next(iter(counts));rails=[];ink=(gray<130).astype(np.uint8)*255
    for level in range(count):
        # Stripe estimates came from an offset window; fit at that actual
        # offset rather than incorrectly attributing its y to the stem x.
        xs=[a['stem_x']+r['sample_side']*.615*unit for a,r in zip(aa,initial)]
        yy=[r['strokes'][level]['y']+beam['slope']*r['sample_side']*.615*unit for r in initial]
        slope,intercept=np.polyfit(xs,yy,1);x1,x2=aa[0]['stem_x'],aa[-1]['stem_x']
        actual=physical_line(ink,[x1,slope*x1+intercept,x2,slope*x2+intercept],unit)
        if actual is None:return None
        rails.append(actual)
    center=(aa[0]['stem_x']+aa[-1]['stem_x'])/2
    rails.sort(key=lambda r:r['slope']*center+r['intercept'])
    if any(abs(a['slope']-b['slope'])>.08 for a,b in zip(rails,rails[1:])):return None
    distances=[(b['slope']-a['slope'])*center+b['intercept']-a['intercept']for a,b in zip(rails,rails[1:])]
    if any(not .45*unit<d<1.2*unit for d in distances):return None
    # Fit/read again with the actual rail slope. Every contact must see the
    # same complete stack; no neighboring pixels can invent a missing rail.
    r=rails[0];final=[read(gray,a['stem_x'],r['slope']*a['stem_x']+r['intercept'],r['slope'],unit)for a in aa]
    if any(v['count']!=count for v in final):return None
    return {'count':count,'actual_rails':rails,'actual_contact_stacks':final,'basis':'independently_traced_parallel_ink_rails','reference_used':False}
