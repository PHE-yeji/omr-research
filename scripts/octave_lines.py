"""Detect dotted/dashed octave spans in real score images.

Digit counters may be diagonal in italic old engravings. Both round dots and
elongated dashes are accepted. An open right-edge span must link to a later
closed span on the same staff before it is considered confirmed.
"""
import json
from pathlib import Path
import cv2
import numpy as np

def staff_lines(staff,x):
    points=staff['points'];xx=[p['source_lines'][0][0] for p in points]
    return [float(np.interp(x,xx,[p['source_lines'][j][1] for p in points])) for j in range(5)]

def detect(image,segmentation,staves_per_system=2):
    gray=cv2.imread(str(image),0) if isinstance(image,(str,Path)) else image
    staffs=segmentation['staffs']
    if not staffs:return []
    unit=float(np.median([np.mean(np.diff([p[1] for p in s['points'][0]['source_lines']])) for s in staffs]))
    ink=(gray<110).astype(np.uint8)*255
    contours,hierarchy=cv2.findContours(ink,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_SIMPLE)
    digits=[];digit_evidence={}
    if hierarchy is not None:
        for i,c in enumerate(contours):
            if hierarchy[0][i][3]!=-1:continue
            x,y,w,h=cv2.boundingRect(c)
            if not .7*unit<h<3.5*unit or not .3<w/h<1.5:continue
            child=hierarchy[0][i][2];holes=[];counter_area=0.
            while child!=-1:
                # Tiny scan pinholes in digits such as 5 are not counters.
                if cv2.contourArea(contours[child])>=max(2,.02*w*h):
                    holes.append(cv2.boundingRect(contours[child]));counter_area+=cv2.contourArea(contours[child])
                child=hierarchy[0][child][0]
            valid=len(holes)==2
            if len(holes)==1:
                # Some engraved italic 8s deliberately leave the lower loop
                # open. Require an upper counter and two separated lower
                # branches, rather than accepting an arbitrary 6 or 9.
                hx,hy,hw,hh=holes[0]
                rows=ink[y:y+h,x:x+w]>0
                split_rows=0
                for row in rows[round(.57*h):round(.88*h)]:
                    runs=[];start=None
                    for j,v in enumerate(list(row)+[False]):
                        if v and start is None:start=j
                        if not v and start is not None:runs.append((start,j));start=None
                    if any(b-a>=2 and d-c>=2 and c-b>=.15*w
                           for (a,b),(c,d) in zip(runs,runs[1:])):split_rows+=1
                valid=(w/h>=.8 and hy+hh/2-y<.5*h and split_rows>=.16*h)
            if valid:
                digits.append([x,y,w,h]);digit_evidence[(x,y,w,h)]={'counter_count':len(holes),'counter_area_fraction':counter_area/(w*h)}
    n,labels,stats,centers=cv2.connectedComponentsWithStats(ink)
    dots=[];mask=np.zeros_like(ink)
    for i,(x,y,w,h,area) in enumerate(stats[1:],1):
        if 2<=area and h<=.45*unit and .08*unit<=w<=3*unit:
            dots.append([int(x),int(y),int(w),int(h)])
            region=labels[y:y+h,x:x+w]
            mask[y:y+h,x:x+w][region==i]=255
    seeds={}
    dots.sort()
    for digit in digits:
        x,y,w,h=digit
        starts=[d for d in dots if x+w-.2*unit<=d[0]<=x+w+3*unit
                and abs(d[1]+d[3]/2-(y+.2*h))<1.2*unit]
        best=[]
        for first in starts:
            chain=[first]
            slope=0.
            while True:
                last=chain[-1];lx=last[0]+last[2]/2;ly=last[1]+last[3]/2
                options=[]
                for d in dots:
                    dx=d[0]+d[2]/2-lx
                    if dx<=max(1,last[2]/2):continue
                    gap=d[0]-last[0]-last[2]
                    if gap>5*unit:break
                    dy=d[1]+d[3]/2-ly
                    tolerance=.25*unit+.18*dx
                    if abs(dy-slope*dx)>tolerance or abs(dy/dx)>.6:continue
                    if gap>3*unit:
                        # Permit a short occlusion only when real ink crosses
                        # the projected line (e.g. a slur joining the dots).
                        xa=last[0]+last[2];xb=d[0]
                        occupied=0
                        for xx in range(xa,xb):
                            yy=round(ly+slope*(xx-lx))
                            if np.any(ink[max(0,yy-2):yy+3,xx]):occupied+=1
                        if occupied<.35*gap:continue
                    options.append((dx+3*abs(dy-slope*dx),d))
                if not options:break
                chain.append(min(options,key=lambda a:a[0])[1])
                recent=chain[-6:]
                fit=np.polyfit([d[0]+d[2]/2 for d in recent],[d[1]+d[3]/2 for d in recent],1)
                slope=float(fit[0])
            if len(chain)>len(best):best=chain
        if len(best)>=4:seeds[tuple(digit)]=best
    results=[]
    for digit,chain in seeds.items():
        x,y,w,h=digit
        if len(chain)<4 or chain[-1][0]-chain[0][0]<4*unit:continue
        recent=chain[-24:]
        slope,intercept=map(float,np.polyfit([a[0]+a[2]/2 for a in recent],[a[1]+a[3]/2 for a in recent],1))
        # Scope membership uses the final near-horizontal segment. The chain
        # itself may begin with a rising section, common over an arpeggio.
        if abs(slope)>.12:continue
        last=chain[-1];line_end=last[0]+last[2]
        line_y=slope*line_end+intercept
        # The hook may itself be dotted. Join short vertical gaps before
        # requiring a downward (above-staff) or upward (below-staff) terminal.
        xa=max(0,round(line_end-.2*unit));xb=min(gray.shape[1],round(line_end+2*unit))
        ya=max(0,round(line_y-2*unit));yb=min(gray.shape[0],round(line_y+2*unit))
        crop=ink[ya:yb,xa:xb]
        joined=cv2.morphologyEx(crop,cv2.MORPH_CLOSE,np.ones((max(2,round(.35*unit)),1),np.uint8))
        vertical=cv2.morphologyEx(joined,cv2.MORPH_OPEN,np.ones((max(3,round(.5*unit)),1),np.uint8))
        _,_,hook_stats,_=cv2.connectedComponentsWithStats(vertical)
        possible=[]
        for hx,hy,hw,hh,area in hook_stats[1:]:
            bx=xa+int(hx);by=ya+int(hy)
            if hw>.55*unit or hh<.6*unit:continue
            expected=slope*bx+intercept
            if by-.3*unit<=expected<=by+hh+.3*unit:
                possible.append([bx,by,int(hw),int(hh)])
        midpoint=(x+line_end)/2;ly=slope*midpoint+intercept
        options=[]
        for si,staff in enumerate(staffs):
            ys=staff_lines(staff,midpoint)
            above=ys[0]-ly;below=ly-ys[-1]
            if .5*unit<above<14*unit:options.append((above,si,1))
            if .5*unit<below<14*unit:options.append((below,si,-1))
        if not options:continue
        linked=[]
        for distance,si,direction in options:
            for b in possible:
                expected=slope*b[0]+intercept
                attached=abs((b[1] if direction==1 else b[1]+b[3])-expected)<.35*unit
                extent=(b[1]+b[3]-expected) if direction==1 else (expected-b[1])
                if attached and extent>.5*unit:linked.append((distance,si,direction,b))
        if linked:
            _,si,direction,hook=min(linked,key=lambda v:v[0])
        else:
            _,si,direction=min(options);hook=None
        end=hook[0]+hook[2] if hook else line_end
        right=max(p['source_lines'][0][0] for p in staffs[si]['points'])
        status='closed' if hook else 'open_at_system_edge' if end>=right-3*unit else 'review_unclosed'
        results.append({'digit_box':list(digit),'dash_boxes':chain,'hook_box':hook,
                        'digit_evidence':digit_evidence[tuple(digit)],
                        'x_start':x,'x_end':end,'slope':slope,'intercept':intercept,
                        'staff_index':si,'direction':direction,'octaves':direction,
                        'status':status,'confirmed':status=='closed','unit':unit,
                        'source':'digit_loop_geometry_and_traced_dotted_or_dashed_line'})
    # A fingering digit inside an already seeded line must not create a
    # second overlapping scope with the same physical terminal.
    unique=[]
    # A fingering 3 can satisfy the open-loop test immediately before a real
    # 8. Prefer a two-counter digit when both seed the same physical line.
    # Among equally supported digits retain the longer complete line.
    for r in sorted(results,key=lambda a:(-a['digit_evidence']['counter_count'],a['x_start'])):
        duplicate=any(r['staff_index']==u['staff_index'] and r['direction']==u['direction']
                      and abs(r['x_end']-u['x_end'])<unit
                      and abs((r['slope']*r['x_end']+r['intercept'])-(u['slope']*u['x_end']+u['intercept']))<.5*unit
                      for u in unique)
        if not duplicate:unique.append(r)
    results=unique
    # Validate continuation in reading order. Repeat-8 at a new system is a
    # fresh explicit seed; an open prior line is only confirmed once this
    # chain reaches a terminal hook on the same logical staff.
    for r in reversed(sorted(results,key=lambda a:(a['staff_index'],a['x_start']))):
        if r['status']!='open_at_system_edge':continue
        next_spans=[n for n in results if n['staff_index']==r['staff_index']+staves_per_system
                    and n['direction']==r['direction'] and n['confirmed']]
        if len(next_spans)==1:
            r['confirmed']=True;r['continuation_to_staff']=next_spans[0]['staff_index']
    return sorted(results,key=lambda a:(a['staff_index'],a['x_start']))

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('case',type=Path);parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    result=detect(args.case/'source.png',json.loads((args.case/'segmentation.json').read_text()))
    args.out.write_text(json.dumps(result,indent=2))
    print(json.dumps([{k:r[k] for k in ['digit_box','x_start','x_end','staff_index','status','confirmed','hook_box']} for r in result]))
