import json,sys
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from octave_lines import staff_lines
from source_backbone_values import stem
p=json.loads((ROOT/'round54/boundary-probe.json').read_text())[-1]['candidates'][0];manifest=json.loads((ROOT/'round53/cached-complete-mendelssohn-v2/manifest.json').read_text());out=[]
for side,page in [('start',manifest['pages'][2]),('stop',manifest['pages'][3])]:
    a=p[side+'_source_assignment'];h=a['head'];x,y=h['center'];case=Path(page['case']);g=cv2.imread(str(case/'source.png'),0);seg=json.loads((case/'segmentation.json').read_text());staff=seg['staffs'][a['staff_index']];ys=staff_lines(staff,x);u=(ys[-1]-ys[0])/4;end=max(q['source_lines'][0][0]for q in staff['points']);s=stem(g,h,u,False);xa=round(x+.4*u)if side=='start'else round(x-4*u);xb=round(end+.3*u)if side=='start'else round(x+1.1*u);ya=round(y+.25*u);yb=round(y+3*u);ink=(g[ya:yb,xa:xb]<140).astype('uint8')
    if s:
        lo,hi=max(0,round(s['x']-.17*u)-xa),min(ink.shape[1],round(s['x']+.17*u)+1-xa)
        if hi>lo:ink[:,lo:hi]=0
    _,labels,stats,centers=cv2.connectedComponentsWithStats(ink);cc=[]
    for i,(xx,yy,w,h,area)in enumerate(stats[1:],1):
        if area<3:continue
        points=np.column_stack(np.where(labels==i));points[:,0]+=ya;points[:,1]+=xa
        profile=[[int(xx),float(np.median(points[points[:,1]==xx,0])),int(np.sum(points[:,1]==xx))]for xx in sorted(set(points[:,1]))]
        cc.append({'label':i,'box':[int(xx+xa),int(yy+ya),int(w),int(h),int(area)],'profile':profile})
    cv2.imwrite(str(ROOT/f'round54/{side}-curve-probe.png'),ink*255);out.append({'side':side,'head':a['head'],'staff_end':end,'u':u,'stem':s,'box':[xa,ya,xb-xa,yb-ya],'components':cc})
(ROOT/'round54/curve-probe.json').write_text(json.dumps(out,indent=2));print(json.dumps([{k:v for k,v in r.items()if k!='components'}|{'components':[{k:v for k,v in c.items()if k!='profile'}for c in r['components']]}for r in out],indent=2))
