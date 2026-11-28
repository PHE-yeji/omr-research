"""Read physical beam/stem/head connections, without imposing a melody shape.

Diagnostic evidence only: beam count does not establish a tuplet ratio or
performance duration. Source heads are never inserted from expected pitches.
"""
import argparse,json,sys
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from octave_lines import staff_lines

def runs(values):
    start=None;out=[]
    for i,v in enumerate(list(values)+[False]):
        if v and start is None:start=i
        elif not v and start is not None:out.append((start,i));start=None
    return out

def physical_line(ink,line,unit):
    x1,y1,x2,y2=map(float,line)
    if x2<=x1:return None
    slope=(y2-y1)/(x2-x1);intercept=y1-slope*x1
    samples=[]
    for x in np.linspace(x1,x2,31):
        xx=round(x);y=slope*x+intercept
        if not 0<=xx<ink.shape[1]:continue
        ya=max(0,round(y-unit));yb=min(ink.shape[0],round(y+unit))
        choices=[(b-a,ya+(a+b-1)/2) for a,b in runs(ink[ya:yb,xx]>0)
                 if a+ya-.3*unit<=y<=b+ya+.3*unit and .16*unit<=b-a<=1.05*unit]
        if choices:
            thickness,cy=max(choices);samples.append((x,cy,thickness))
    if len(samples)<24 or np.median([a[2] for a in samples])<.2*unit:return None
    fit=np.polyfit([a[0] for a in samples],[a[1] for a in samples],1)
    if np.median([abs(y-np.polyval(fit,x)) for x,y,_ in samples])>.17*unit:return None
    slope,intercept=map(float,fit)
    def supported(x):
        if not 0<=x<ink.shape[1]:return False
        y=slope*x+intercept;ya=max(0,round(y-unit));yb=min(ink.shape[0],round(y+unit))
        return any(b-a>=.18*unit and a+ya-.2*unit<=y<=b+ya+.2*unit
                   for a,b in runs(ink[ya:yb,x]>0))
    ends=[]
    for start,direction in [(round(x1),-1),(round(x2),1)]:
        last=start;gap=0
        for x in range(start,-1 if direction<0 else ink.shape[1],direction*max(1,round(unit/5))):
            if supported(x):last=x;gap=0
            else:gap+=max(1,round(unit/5))
            if gap>unit:break
        ends.append(last)
    return {'x_start':ends[0],'x_end':ends[1],'slope':slope,'intercept':intercept,
            'thickness':float(np.median([a[2] for a in samples])),'sample_support':len(samples)/31,'unit':unit}

def detect(image,segmentation):
    gray=cv2.imread(str(image),0) if isinstance(image,(Path,str)) else image
    ink=(gray<110).astype(np.uint8)*255
    # Thin scanned stems can be much lighter than their heads and beams.
    # Preserve those pixels only in the narrowly constrained stem paths.
    stem_ink=gray<200
    staffs=segmentation['staffs'];heads=segmentation['heads']
    unit=float(np.median([(p['source_lines'][-1][1]-p['source_lines'][0][1])/4
                          for s in staffs for p in s['points']]))
    lines=cv2.HoughLinesP(ink,1,np.pi/1800,threshold=max(35,round(2*unit)),minLineLength=round(3.5*unit),maxLineGap=round(.7*unit))
    beams=[]
    if lines is not None:
        for x1,y1,x2,y2 in lines[:,0]:
            if x1>x2:x1,x2,y1,y2=x2,x1,y2,y1
            if x2==x1 or abs((y2-y1)/(x2-x1))>.5:continue
            candidate=physical_line(ink,[x1,y1,x2,y2],unit)
            if candidate is not None:beams.append(candidate)
    # Global Hough voting can exhaust its support on long staff lines and
    # miss a short sloped beam altogether. Search a head-centred source patch
    # only when no current physical line can reach that head. These are new
    # ink proposals; the same stem/path checks below must still validate them.
    searched=[]
    for head in heads:
        hx,hy=head['center']
        if any(b['x_start']-unit<=hx<=b['x_end']+unit and
               1.2*unit<=abs(b['slope']*hx+b['intercept']-hy)<=15*unit for b in beams):continue
        if any(abs(hx-x)<4*unit and abs(hy-y)<3*unit for x,y in searched):continue
        searched.append((hx,hy))
        xa=max(0,round(hx-6*unit));xb=min(gray.shape[1],round(hx+6*unit))
        ya=max(0,round(hy-7*unit));yb=min(gray.shape[0],round(hy+7*unit))
        local=cv2.HoughLinesP(ink[ya:yb,xa:xb],1,np.pi/1800,threshold=max(20,round(1.2*unit)),
                              minLineLength=round(2.5*unit),maxLineGap=round(.45*unit))
        if local is None:continue
        for x1,y1,x2,y2 in local[:,0]:
            x1+=xa;x2+=xa;y1+=ya;y2+=ya
            if x1>x2:x1,x2,y1,y2=x2,x1,y2,y1
            if x2==x1 or abs((y2-y1)/(x2-x1))>.5:continue
            candidate=physical_line(ink,[x1,y1,x2,y2],unit)
            if candidate is not None:beams.append(candidate)
    unique=[]
    for b in sorted(beams,key=lambda a:a['x_end']-a['x_start'],reverse=True):
        duplicate=False
        for old in unique:
            lo=max(old['x_start'],b['x_start']);hi=min(old['x_end'],b['x_end'])
            if hi<=lo:continue
            x=(lo+hi)/2
            if abs((old['slope']*x+old['intercept'])-(b['slope']*x+b['intercept']))<.22*unit and abs(old['slope']-b['slope'])<.04:
                duplicate=True;break
        if not duplicate:unique.append(b)
    for bi,beam in enumerate(unique):
        beam['id']=bi;members=[]
        for hi,head in enumerate(heads):
            hx,hy=head['center']
            if not beam['x_start']-unit<=hx<=beam['x_end']+unit:continue
            by=beam['slope']*hx+beam['intercept'];distance=by-hy
            if not 1.2*unit<=abs(distance)<=15*unit:continue
            stem_candidates=[]
            for x in range(max(0,round(hx-.9*unit)),min(ink.shape[1],round(hx+.9*unit)+1)):
                # Up stems leave the right side of a head; down stems the
                # left. Without this contact constraint a dense scale head
                # can attach to its neighbour's darker stem, inventing chords
                # and even admitting a double-sharp as a second notehead.
                contact=(x-hx)*(1 if distance<0 else -1)
                if contact<.08*unit:continue
                by=beam['slope']*x+beam['intercept']
                ya=max(0,round(min(by,hy)-.35*unit));yb=min(ink.shape[0],round(max(by,hy)+.35*unit)+1)
                path=stem_ink[ya:yb,x]
                if path.size==0:continue
                # Small gaps from scan wear may be closed, but require nearly
                # the whole physical vertical stem, not just endpoints.
                if np.mean(path)<.72:continue
                gaps=runs(~path)
                if max([b-a for a,b in gaps] or [0])>.65*unit:continue
                stem_candidates.append((float(np.mean(path))-.04*abs(x-hx)/unit,x,by))
            if not stem_candidates:
                # Scanned stems lean or warp slightly; a fixed image column
                # can cross several long white gaps despite a real stroke.
                # Search straight narrow paths with bounded drift instead.
                drift=min(.7*unit,.08*abs(distance)+2)
                for sx in range(max(1,round(hx-.9*unit)),min(ink.shape[1]-1,round(hx+.9*unit)+1),2):
                    if (sx-hx)*(1 if distance<0 else -1)<.08*unit:continue
                    for delta in np.linspace(-drift,drift,9):
                        ex=sx+delta;by=beam['slope']*ex+beam['intercept']
                        ya=max(0,round(min(by,hy)-.25*unit));yb=min(ink.shape[0],round(max(by,hy)+.25*unit)+1)
                        yy=np.arange(ya,yb);xx=np.rint(sx+(yy-hy)*(ex-sx)/(by-hy)).astype(int)
                        if not yy.size:continue
                        xx=np.clip(xx,1,ink.shape[1]-2)
                        path=stem_ink[yy,xx-1]|stem_ink[yy,xx]|stem_ink[yy,xx+1]
                        if np.mean(path)<.82:continue
                        if max([b-a for a,b in runs(~path)] or [0])>.55*unit:continue
                        stem_candidates.append((float(np.mean(path))-.04*abs(sx-hx)/unit-.015*abs(delta)/unit,float(ex),by))
            if stem_candidates:
                support,sx,by=max(stem_candidates)
                members.append({'head_id':hi,'head_center':head['center'],'stem_x':sx,
                                'beam_y':by,'stem_direction':'down' if by>hy else 'up','stem_support':support})
        groups=[]
        for member in sorted(members,key=lambda m:m['stem_x']):
            if not groups or member['stem_x']-np.mean([m['stem_x'] for m in groups[-1]])>.5*unit:groups.append([])
            groups[-1].append(member)
        beam['attacks']=[{'stem_x':float(np.mean([m['stem_x'] for m in group])),
                         'head_ids':[m['head_id'] for m in group],'heads':group} for group in groups]
        beam['heads']=len(members);beam['attack_count']=len(groups)
    return {'beams':unique,'unit':unit,'reference_used':False,
            'pitch_contour_or_interval_restriction':False,'tuplet_ratio_inferred':False,'performance_duration_inferred':False}

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('case',type=Path);ap.add_argument('--out',type=Path,required=True)
    args=ap.parse_args();a=detect(args.case/'source.png',json.loads((args.case/'segmentation.json').read_text()))
    args.out.parent.mkdir(exist_ok=True,parents=True);args.out.write_text(json.dumps(a,indent=2))
    print(json.dumps([{'id':b['id'],'span':[b['x_start'],b['x_end']],'y':b['slope']*((b['x_start']+b['x_end'])/2)+b['intercept'],
                       'attacks':b['attack_count'],'heads':b['heads']} for b in a['beams'] if b['attack_count']>=8],indent=2))
