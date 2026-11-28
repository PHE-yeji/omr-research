"""Read and own actual undotted rest glyphs, independently of decoder type."""
import copy,collections
from fractions import Fraction as F
import cv2,numpy as np
from source_rest_values import read as components
from octave_lines import staff_lines
from source_restful_partition import VALUES
from source_mixed_lobes import fit as head_fit,templates as head_templates
FIELDS=['staff','voice','onset','duration','type','dots','grace']
def events(root):
    result={};division=1
    for mi,m in enumerate(root.findall('part/measure'),1):
        cursor=F(0);last=F(0);rows=[]
        for c in m:
            if c.tag=='attributes'and c.findtext('divisions'):division=int(c.findtext('divisions'))
            elif c.tag in['backup','forward']:cursor+=F(int(c.findtext('duration','0')),division)*(-1 if c.tag=='backup'else 1)
            elif c.tag=='note':
                chord=c.find('chord')is not None;grace=c.find('grace')is not None;onset=last if chord else cursor
                if not chord:last=onset
                duration=F(int(c.findtext('duration','0')),division)
                if c.find('rest')is not None:rows.append({'index':len(rows),'node':c,'staff':c.findtext('staff','1'),'voice':c.findtext('voice','1'),'onset':str(onset),'duration':str(duration),'type':c.findtext('type'),'dots':len(c.findall('dot')),'grace':grace,'token_key':c.get('omr-clock-token')})
                if not chord and not grace:cursor+=duration
        result[mi]=rows
    return result

def dot_candidates(gray,box,staff,u,notes=None):
    x,y,w,h=box;xa=max(0,round(x+w+.05*u));xb=min(gray.shape[1],round(x+w+1.5*u));ya=max(0,round(y-.5*u));yb=min(gray.shape[0],round(y+h+.5*u));a=(gray[ya:yb,xa:xb]<140).astype('uint8')
    # Remove actual continuous horizontal ink instead of approximate segmented
    # staff rows. A dot can cross a real line a few pixels from that estimate.
    lx,rx=max(0,round(xa-6*u)),min(gray.shape[1],round(xb+6*u));wide=(gray[ya:yb,lx:rx]<140).astype('uint8')
    horizontal=cv2.morphologyEx(wide,cv2.MORPH_OPEN,np.ones((1,max(3,round(6*u))),np.uint8))[:,xa-lx:xb-lx]
    a=a*(1-horizontal)
    if notes is not None:
        # A dot may attach to a following head. Explain that head using a
        # positive source fit, then veto any connected residual in this slot.
        for r in notes:
            hx,hy=r['head']['center']
            if not (xa-u<hx<xb+u and ya-u<hy<yb+u):continue
            fits=[f for f in head_fit(gray,r['head'],r['physical_staff'],u)if f['accepted']and np.hypot(*(np.array(f['center'])-r['head']['center']))<.35*u]
            if len(fits)!=1:return [{'reason':'adjacent_source_head_shape_not_unique'}]
            f=fits[0];t=next(t['ink']for t in head_templates(round(u,1))if t['kind']==f['kind']and t['font']==f['font']);left,top=f['center'][0]-t.shape[1]//2,f['center'][1]-t.shape[0]//2;lo,hi=max(xa,left),min(xb,left+t.shape[1]);aa,bb=max(ya,top),min(yb,top+t.shape[0])
            if hi>lo and bb>aa:a[aa-ya:bb-ya,lo-xa:hi-xa]*=1-t[aa-top:bb-top,lo-left:hi-left]
            stem=r['value']['stem'];low,high=sorted([stem['head_y'],stem['free_y']]);lo,hi=max(xa,round(stem['x']-.16*u)),min(xb,round(stem['x']+.16*u)+1);aa,bb=max(ya,round(low)),min(yb,round(high)+1)
            if hi>lo and bb>aa:a[aa-ya:bb-ya,lo-xa:hi-xa]=0
        _,_,residue,_=cv2.connectedComponentsWithStats(a)
        unexpected=[list(map(int,b))for b in residue[1:]if b[4]>1]
        if unexpected:return [{'reason':'unexplained_ink_next_to_source_rest','components':unexpected}]
    # Rejoin only the small vertical gap left where that measured line crossed
    # a round glyph. This is an uncertainty veto, never positive rest evidence.
    a=cv2.morphologyEx(a,cv2.MORPH_CLOSE,np.ones((max(3,round(.25*u)),1),np.uint8))
    _,_,stats,_=cv2.connectedComponentsWithStats(a);found=[]
    for px,py,pw,ph,area in stats[1:]:
        if px==0 or py==0 or px+pw>=a.shape[1]or py+ph>=a.shape[0]:continue
        exposed=max(1,int(np.sum(1-horizontal[py:py+ph,px:px+pw])))
        if .12*u<pw<.7*u and .12*u<ph<.7*u and .5<pw/max(1,ph)<2 and area>.04*u*u and area/exposed>.45:found.append([int(xa+px),int(ya+py),int(pw),int(ph),int(area)])
    return found

def read(gray,seg,sis,barlines,u,notes=None):
    left,right=barlines;mid=(left['x']+right['x'])/2;top=staff_lines(seg['staffs'][sis[0]],mid)[0]-3*u;bottom=staff_lines(seg['staffs'][sis[1]],mid)[-1]+3*u;rr=components(gray,[left['x']+.15*u,top,right['x']-.15*u,bottom],u);rests=[];uncertain=[]
    for proof in rr:
        if not proof['accepted']:continue
        x,y,w,h=proof['box'];cx,cy=x+w/2,y+h/2;si=min(sis,key=lambda si:abs(np.mean(staff_lines(seg['staffs'][si],cx))-cy));dots=dot_candidates(gray,proof['box'],seg['staffs'][si],u,notes)
        if dots:uncertain.append({'reason':'source_rest_dot_requires_separate_proof','glyph':proof,'possible_dots':dots});continue
        rests.append({'rest':True,'source_rest_id':len(rests),'staff':str(sis.index(si)+1),'staff_index':si,'x':cx,'type':proof['kind'],'dots':0,'value':{'type':proof['kind'],'dots':0},'duration':str(VALUES[proof['kind']]),'proof':proof,'adjacent_dot_candidates':dots,'current_rest_index':None})
    return {'rows':rests,'uncertain':uncertain,'all_component_candidates':rr}

def bind(old,tagged,current,source_rests,tokens,u):
    sig=lambda r:tuple(r[k]for k in FIELDS)
    if[sig(r)for r in old]!=[sig(r)for r in tagged]or collections.Counter(map(sig,old))!=collections.Counter(map(sig,current)):return None
    remaining=list(current);matched=[]
    for r in old:
        options=[q for q in remaining if sig(q)==sig(r)]
        if len(options)!=1:return None
        q=options[0];remaining.remove(q);matched.append(q)
    result=copy.deepcopy(source_rests);used=set();omissions=[]
    for oldrow,modelrow,now in zip(old,tagged,matched):
        key=modelrow['token_key']
        if key is None:return None
        pi,ti=map(int,key.split(':'));token=tokens[pi-1][ti];point=token.get('image_coordinates')
        if point is None:return None
        nearby=[r for r in result if r['source_rest_id']not in used and r['staff']==now['staff']and abs(r['x']-point[0])<1.5*u];typed=[r for r in nearby if r['type']==now['type']and r['duration']==now['duration']and r['dots']==now['dots']];options=typed if typed else nearby
        if len(options)>1:return None
        identity={k:now[k]for k in FIELDS}
        if options:
            r=options[0];r.update(current_rest_index=now['index'],source_model_rest=identity,token_index=ti);used.add(r['source_rest_id'])
        else:
            n=now['node']
            if n.attrib or any(c.tag not in['rest','duration','voice','type','dot','staff','notations']for c in n)or any(len(c)for c in n.findall('notations')):return None
            omissions.append({'current_rest_index':now['index'],'source_model_rest':identity,'token_index':ti,'token':token,'point':point})
    return {'source_rests':result,'unmatched_model_rests':omissions}
