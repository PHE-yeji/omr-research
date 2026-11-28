"""Group source glyphs without joining a curved bracket pair to its interior."""
import numpy as np

def raw_intervals(ink):
    support=np.any(ink,axis=0)
    starts=np.flatnonzero(support & ~np.r_[False,support[:-1]])
    ends=np.flatnonzero(support & ~np.r_[support[1:],False])+1
    return [[int(a),int(b)]for a,b in zip(starts,ends)]

def bracket(ink,a,b,h):
    yy,xx=np.nonzero(ink[:,a:b])
    if not len(yy):return None
    height=int(yy.max()-yy.min()+1);width=b-a
    if not .7*h<=height<=1.2*h or not .16<=width/height<=.42:return None
    relative=yy-yy.min();centers=[]
    for lo,hi in [(0,.25),(.375,.625),(.75,1)]:
        chosen=xx[(relative>=lo*height)&(relative<hi*height)]
        if not len(chosen):return None
        centers.append(float(np.median(chosen)))
    top,middle,bottom=centers
    da,db=top-middle,bottom-middle
    if da*db<=0 or min(abs(da),abs(db))<.04*height or abs((da+db)/2)<.075*height:return None
    return {'orientation':'left'if da>0 else'right','height':height,'top':int(yy.min()),'bottom':int(yy.max()+1),
        'x_bounds':[a,b],'curve_column_centers':centers,'ink_pixels':len(yy)}

def glyph_groups(gray,row):
    xa,_,xb,_=row['box'];top,bottom=row['top'],row['bottom'];h=bottom-top
    ink=gray[top:bottom,xa:xb]<150
    intervals=raw_intervals(ink)
    brackets={i:bracket(ink,a,b,h)for i,(a,b)in enumerate(intervals)}
    excluded={};pairs=[]
    for i,left in brackets.items():
        if not left or left['orientation']!='left':continue
        matches=[]
        for j,right in brackets.items():
            if j<=i or not right or right['orientation']!='right':continue
            interior=intervals[j][0]-intervals[i][1]
            if not .55*h<=interior<=1.5*h or abs(left['height']-right['height'])>.2*h:continue
            if abs(left['top']-right['top'])>.2*h or abs(left['bottom']-right['bottom'])>.2*h:continue
            if j-i<2:continue
            inside=ink[:,intervals[i][1]:intervals[j][0]]
            yy,xx=np.nonzero(inside)
            if not len(yy)or yy.max()-yy.min()+1<.65*h:continue
            matches.append(j)
        if len(matches)==1:
            j=matches[0];excluded[i]=left;excluded[j]=brackets[j];pairs.append((i,j))
    groups=[]
    for i,(a,b)in enumerate(intervals):
        if i in excluded:continue
        if groups and a-groups[-1][1]<=max(2,round(.18*h)):
            groups[-1][1]=b
        else:groups.append([a,b])
    result=[]
    for a,b in groups:
        yy,xx=np.nonzero(ink[:,a:b])
        if not len(yy):continue
        width=b-a;height=int(yy.max()-yy.min()+1)
        if not .15*h<=width<=1.6*h or height>3*width:continue
        g={'x':(a+b)/2+xa,'box':[a+xa,int(yy.min())+top,b+xa,int(yy.max())+top+1],
            'ink_pixels':len(yy),'height':height,'width':width}
        enclosed=[(i,j)for i,j in pairs if intervals[i][1]<=a and b<=intervals[j][0]]
        if len(enclosed)==1:
            i,j=enclosed[0]
            g['paired_parenthesis_projection_separation']={
                'left':{**excluded[i],'source_x_bounds':[v+xa for v in excluded[i]['x_bounds']]},
                'right':{**excluded[j],'source_x_bounds':[v+xa for v in excluded[j]['x_bounds']]},
                'source_pixels_not_modified':True}
        result.append(g)
    return result
