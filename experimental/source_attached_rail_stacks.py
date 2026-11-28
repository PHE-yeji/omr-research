"""Independently trace rails across a complete physical stem group."""
import cv2,numpy as np
from beam_graph import runs

def fit_rail(ink, x1, x2, slope, intercept, contacts, unit):
    """Fit beam centres between stems; junctions merge all rail runs."""
    xx=[x for x in range(round(x1),round(x2)+1)
        if all(abs(x-c)>.24*unit for c in contacts)]
    if len(xx)<unit:return None
    samples=[]
    for x in xx:
        y=slope*x+intercept;ya=max(0,round(y-unit));yb=min(ink.shape[0],round(y+unit))
        choices=[(abs((ya+(a+b-1)/2)-y),ya+(a+b-1)/2,b-a)
                 for a,b in runs(ink[ya:yb,x]>0)
                 if .22*unit<=b-a<=.78*unit and a+ya-1<=y<=b+ya+1]
        if choices:
            _,cy,t=min(choices);samples.append((x,cy,t))
    if len(samples)<.88*len(xx):return None
    slope,intercept=map(float,np.polyfit([s[0]for s in samples],[s[1]for s in samples],1))
    if np.quantile([abs(y-slope*x-intercept)for x,y,t in samples],.9)>.12*unit:return None
    # Every gap between successive physical stems must contain the rail.
    for a,b in zip(contacts,contacts[1:]):
        expected=[x for x in xx if a<x<b];actual=[x for x,y,t in samples if a<x<b]
        if not expected or len(actual)<.88*len(expected):return None
    return {'x_start':x1,'x_end':x2,'slope':slope,'intercept':intercept,
            'thickness':float(np.median([s[2]for s in samples])),
            'sample_support':len(samples)/len(xx),'unit':unit}

def read(gray,beam,unit):
    aa=sorted(beam['attacks'],key=lambda a:a['stem_x']);x1,x2=aa[0]['stem_x'],aa[-1]['stem_x']
    if x2-x1<2*unit:return None
    xa=max(0,round(x1-.3*unit));xb=min(gray.shape[1],round(x2+.3*unit));yy=[beam['slope']*x+beam['intercept']for x in[x1,x2]];ya=max(0,round(min(yy)-3.5*unit));yb=min(gray.shape[0],round(max(yy)+3.5*unit))
    ink=(gray<130).astype(np.uint8)*255;lines=cv2.HoughLinesP(ink[ya:yb,xa:xb],1,np.pi/1800,threshold=max(20,round((x2-x1)*.4)),minLineLength=round((x2-x1)*.78),maxLineGap=round(.25*unit));choices=[]
    if lines is None:return None
    for xx1,y1,xx2,y2 in lines[:,0]:
        xx1+=xa;xx2+=xa;y1+=ya;y2+=ya
        if xx2<xx1:xx1,xx2,y1,y2=xx2,xx1,y2,y1
        if xx2==xx1:continue
        slope=(y2-y1)/(xx2-xx1)
        if abs(slope)>.5:continue
        intercept=y1-slope*xx1;rail=fit_rail(ink,x1,x2,slope,intercept,[a['stem_x']for a in aa],unit)
        if rail is None or rail['sample_support']<.9 or rail['x_start']>x1+.25*unit or rail['x_end']<x2-.25*unit:continue
        # A slur may run parallel to a real beam. It cannot count as another
        # rail until every observed stem reaches it with a complete path.
        attached=True;rail_contacts=[]
        for attack in aa:
            for h in attack['heads']:
                sx=h.get('stem_x',attack['stem_x']);hx,hy=h['head_center'];by=rail['slope']*sx+rail['intercept']
                yy=np.arange(round(min(hy,by)),round(max(hy,by))+1);xx=round(sx)
                if not 1<=xx<gray.shape[1]-1 or yy.min()<0 or yy.max()>=gray.shape[0]:attached=False;break
                path=np.any(gray[yy,xx-1:xx+2]<160,axis=1);support=float(path.mean());gap=max([b-a for a,b in runs(~path)]or[0])
                if support<.985 or gap>.12*unit:attached=False;break
                rail_contacts.append({'head_id':h['head_id'],'stem_x':sx,'actual_path_support':support,'largest_gap_pixels':gap})
            if not attached:break
        if not attached:continue
        rail['independent_complete_stem_contact_proofs']=rail_contacts
        mid=(x1+x2)/2;y=rail['slope']*mid+rail['intercept']
        if any(abs(y-(r['slope']*mid+r['intercept']))<.3*unit for r in choices):continue
        choices.append(rail)
    choices.sort(key=lambda r:r['slope']*(x1+x2)/2+r['intercept']);stacks=[]
    for r in choices:
        if not stacks:stacks.append([r]);continue
        old=stacks[-1][-1];gaps=[(r['slope']-old['slope'])*x+r['intercept']-old['intercept']for x in[x1,x2]]
        if all(.4*unit<gap<1.2*unit for gap in gaps)and abs(r['slope']-old['slope'])<.06:stacks[-1].append(r)
        else:stacks.append([r])
    stacks=[rr for rr in stacks if any(abs(r['slope']*(x1+x2)/2+r['intercept']-(beam['slope']*(x1+x2)/2+beam['intercept']))<2*unit for r in rr)]
    if not stacks:return None
    best=max(stacks,key=lambda rr:len(rr))
    contacts=[]
    for attack in aa:
        for h in attack['heads']:
            sx=h.get('stem_x',attack['stem_x']);hx,hy=h['head_center']
            by=(min if h['stem_direction']=='up'else max)(r['slope']*sx+r['intercept']for r in best)
            yy=np.arange(round(min(hy,by)),round(max(hy,by))+1);xx=round(sx)
            if not 1<=xx<gray.shape[1]-1:return None
            path=np.any(gray[yy,xx-1:xx+2]<160,axis=1)
            support=float(np.mean(path))
            if support<.93 or max([b-a for a,b in runs(~path)]or[0])>.3*unit:return None
            contacts.append({'head_id':h['head_id'],'stem_x':sx,'source_path_support':support})
    return {'count':len(best),'actual_rails':best,'actual_contacts':contacts,'source_stem_span':[x1,x2],'basis':'continuous_parallel_rails_across_all_actual_contacts','reference_used':False}
