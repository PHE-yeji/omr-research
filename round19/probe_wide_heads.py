"""Read peaks inside horizontally merged notehead masks; no pitch/count prior."""
import json,sys
from pathlib import Path
import cv2,numpy as np
from scipy.ndimage import maximum_filter,label
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
folder=ROOT/'round18/op27-full-entry';c=folder/'baseline/page-05';cache=folder/'page-05';gray=cv2.imread(str(c/'source.png'),0);mask=cv2.imread(str(cache/'masks/notehead.png'),0)
mapping=json.loads((cache/'masks/mapping.json').read_text());sx,sy=mapping['scale'];ox,oy=mapping['origin'];seg=json.loads((cache/'augmented-segmentation.json').read_text());u=json.loads((cache/'beam-graph.json').read_text())['unit']
_,labs,stats,centers=cv2.connectedComponentsWithStats(mask);rows=[]
for li,(x,y,w,h,area)in enumerate(stats[1:],1):
    if w*sx<4*u or h*sy>5*u:continue
    ink=(labs[y:y+h,x:x+w]==li).astype(np.uint8);dist=cv2.distanceTransform(np.pad(ink,1),cv2.DIST_L2,5)[1:-1,1:-1]
    peaks=(dist==maximum_filter(dist,size=max(3,round(.7*u/sx))))&(dist>.20*u/min(sx,sy));labels,n=label(peaks);points=[]
    for i in range(1,n+1):
        yy,xx=np.where(labels==i);px,py=float(np.mean(xx)),float(np.mean(yy));cx=ox+(x+px)*sx;cy=oy+(y+py)*sy
        core=gray[max(0,round(cy-.2*u)):round(cy+.2*u)+1,max(0,round(cx-.3*u)):round(cx+.3*u)+1];support=float(np.mean(core<150))
        if support<.65:continue
        points.append({'center':[cx,cy],'radius':float(dist[round(py),round(px)]*min(sx,sy)),'actual_core_ink':support})
    rows.append({'mask_label':li,'source_box':[ox+x*sx,oy+y*sy,w*sx,h*sy],'points':points})
OUT=ROOT/'round19/wide-head-probe';OUT.mkdir(exist_ok=True)
(OUT/'results.json').write_text(json.dumps(rows,indent=2))
im=cv2.cvtColor(gray,cv2.COLOR_GRAY2BGR)
for r in rows:
    x,y,w,h=r['source_box'];cv2.rectangle(im,(round(x),round(y)),(round(x+w),round(y+h)),(255,0,0),2)
    for p in r['points']:cv2.circle(im,tuple(round(v)for v in p['center']),7,(0,0,255),2)
cv2.imwrite(str(OUT/'lower-source-overlay.png'),im[3000:3300,1450:2400]);print(json.dumps(rows,indent=2))
