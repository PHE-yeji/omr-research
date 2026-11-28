"""Recover compact actual ink cores from masks joined by thin staff ink.

The neural mask proposes regions; independently measured source ink must
confirm every head. Neither decoder notes nor expected counts are inputs.
"""
import copy,json
from pathlib import Path
import cv2,numpy as np
from scipy.ndimage import maximum_filter,label

def augment(image,segmentation,mask_dir):
    gray=cv2.imread(str(image),0)if not isinstance(image,np.ndarray)else image
    mask=cv2.imread(str(Path(mask_dir)/'notehead.png'),0);mapping=json.loads((Path(mask_dir)/'mapping.json').read_text());sx,sy=mapping['scale'];ox,oy=mapping['origin']
    unit=float(np.median([(p['source_lines'][-1][1]-p['source_lines'][0][1])/4 for s in segmentation['staffs']for p in s['points']]))
    def core(center):
        x,y=center;patch=gray[max(0,round(y-.2*unit)):min(gray.shape[0],round(y+.2*unit)+1),max(0,round(x-.3*unit)):min(gray.shape[1],round(x+.3*unit)+1)]
        return float(np.mean(patch<150))if patch.size else 0
    result=copy.deepcopy(segmentation);heads=result['heads'];invalid=[]
    for i,h in enumerate(heads):
        # The dimensions originate in the model grid. Use conservative
        # thresholds under either source/grid unit convention.
        w,height=h['size'];ink=core(h['center'])
        if max(w,height)>2*unit and ink<.3:invalid.append(i)
    _,labels,boxes,_=cv2.connectedComponentsWithStats(mask);proposals=[]
    for li,(x,y,w,h,area)in enumerate(boxes[1:],1):
        if w*sx<.5*unit or h*sy<.4*unit:continue
        component=(labels[y:y+h,x:x+w]==li).astype(np.uint8)
        dist=cv2.distanceTransform(np.pad(component,1),cv2.DIST_L2,5)[1:-1,1:-1]
        peaks=(dist==maximum_filter(dist,size=max(3,round(.7*unit/min(sx,sy)))))&(dist>.20*unit/min(sx,sy))
        ll,n=label(peaks)
        for peak in range(1,n+1):
            yy,xx=np.where(ll==peak);px,py=float(np.mean(xx)),float(np.mean(yy));cx,cy=ox+(x+px)*sx,oy+(y+py)*sy
            support=core([cx,cy])
            if support<.75:continue
            nearby=[i for i,old in enumerate(heads)if i not in invalid and abs(old['center'][0]-cx)<.65*unit and abs(old['center'][1]-cy)<.5*unit]
            if nearby:continue
            # Extract only the compact thick core, not the connected staff
            # line. Both horizontal and vertical diameter must be head-sized.
            threshold=.45*float(dist[round(py),round(px)]);binary=(dist>threshold).astype(np.uint8);_,islands,stats,_=cv2.connectedComponentsWithStats(binary)
            idx=islands[round(py),round(px)];bx,by,bw,bh,_=map(int,stats[idx])
            if not .4*unit<bw*sx<1.8*unit or not .3*unit<bh*sy<1.4*unit:continue
            # Preserve sloped oval center using the original mask's local
            # bounded lobe, not the midpoint of a long enclosing rectangle.
            radius_x=round(.85*unit/sx);radius_y=round(.6*unit/sy);xa=max(0,round(px)-radius_x);xb=min(w,round(px)+radius_x+1);ya=max(0,round(py)-radius_y);yb=min(h,round(py)+radius_y+1)
            local=component[ya:yb,xa:xb];ys,xs=np.where(local)
            if not len(xs):continue
            candidate={'center':[cx,cy],'size':[float(bw*sx),float(bh*sy)],'source':'compact_mask_core_confirmed_by_actual_scan',
              'source_evidence':{'mask_component':li,'mask_box':[int(x),int(y),int(w),int(h)],'core_radius_source_pixels':float(dist[round(py),round(px)]*min(sx,sy)),'actual_head_core_ink':support,'expected_note_count_used':False}}
            if any(abs(p['center'][0]-cx)<.5*unit and abs(p['center'][1]-cy)<.5*unit for p in proposals):continue
            proposals.append(candidate)
    # Remove only physically disproved malformed objects; preserve an audit
    # mapping because IDs in old beam caches are no longer valid afterwards.
    result['heads']=[h for i,h in enumerate(heads)if i not in invalid]+proposals
    result['mask_core_recovery']={'removed_invalid_heads':[{'old_id':i,'head':heads[i],'actual_core_ink':core(heads[i]['center'])}for i in invalid],
        'added_heads':proposals,'beam_graph_requires_redetection':True,'reference_used':False}
    return result

if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('--case',type=Path,required=True);ap.add_argument('--cache',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    s=json.loads((a.cache/'augmented-segmentation.json').read_text());r=augment(a.case/'source.png',s,a.cache/'masks');a.out.mkdir(exist_ok=True,parents=True)
    (a.out/'segmentation.json').write_text(json.dumps(r,indent=2));print(json.dumps({'removed':len(r['mask_core_recovery']['removed_invalid_heads']),'added':len(r['mask_core_recovery']['added_heads']),'lower_added':[h['center']for h in r['mask_core_recovery']['added_heads']if h['center'][0]>1500 and h['center'][1]>3000]},indent=2))
