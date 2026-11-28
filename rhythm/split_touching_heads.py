"""Split touching segmentation blobs only with two independently visible lobes.

No expected note count, interval or melody is used. Both the segmentation and
actual scan must show a narrow waist between substantial head-sized regions.
"""
import argparse,json
from pathlib import Path
import cv2,numpy as np

def augment(image,segmentation,mask_dir):
    gray=cv2.imread(str(image),0);mask=cv2.imread(str(mask_dir/'notehead.png'),0)
    mapping=json.loads((mask_dir/'mapping.json').read_text());ox,oy=mapping['origin'];sx,sy=mapping['scale']
    staffs=segmentation['staffs'];unit=float(np.median([(p['source_lines'][-1][1]-p['source_lines'][0][1])/4 for s in staffs for p in s['points']]))
    _,labels,stats,_=cv2.connectedComponentsWithStats(mask)
    proposals=[]
    for label,(x,y,w,h,area) in enumerate(stats[1:],1):
        if not .6*unit<w*sx<2*unit or not 1.3*unit<h*sy<3.2*unit:continue
        local=(labels[y:y+h,x:x+w]==label).astype(np.uint8)
        padded=np.pad(local,1);dist=cv2.distanceTransform(padded,cv2.DIST_L2,5)[1:-1,1:-1]
        profile=dist.max(axis=1)
        candidates=[]
        for cut in range(max(2,round(.25*h)),min(h-2,round(.75*h))):
            upper=float(profile[:cut].max());lower=float(profile[cut:].max())
            if min(upper,lower)*min(sx,sy)<.18*unit:continue
            if profile[cut]>.6*min(upper,lower):continue
            top=np.unravel_index(np.argmax(dist[:cut]),dist[:cut].shape)
            bottom=np.unravel_index(np.argmax(dist[cut:]),dist[cut:].shape);bottom=(bottom[0]+cut,bottom[1])
            if not .55*unit<(bottom[0]-top[0])*sy<1.7*unit:continue
            if abs(bottom[1]-top[1])*sx>.8*unit:continue
            # The scan must have ink at both lobe cores and a thinner neck.
            centers=[(ox+(x+px)*sx,oy+(y+py)*sy) for py,px in [top,bottom]]
            ink_support=[]
            for hx,hy in centers:
                patch=gray[max(0,round(hy-.15*unit)):round(hy+.15*unit)+1,
                           max(0,round(hx-.2*unit)):round(hx+.2*unit)+1]
                ink_support.append(float(np.mean(patch<180)))
            if min(ink_support)<.7:continue
            xa=max(0,round(ox+x*sx));xb=min(gray.shape[1],round(ox+(x+w)*sx))
            cut_y=round(oy+(y+cut)*sy)
            band=gray[max(0,cut_y-round(.15*unit)):cut_y+round(.15*unit)+1,xa:xb]<180
            widths=np.sum(band,axis=1)
            # One full-width ledger row may pass through the waist. Require
            # a neighboring real scan row to narrow substantially as well.
            if not len(widths) or min(widths)>.75*(xb-xa):continue
            candidates.append((float(profile[cut]/min(upper,lower)),cut,centers,ink_support))
        if not candidates:continue
        ratio,cut,centers,support=min(candidates)
        box=[ox+x*sx,oy+y*sy,w*sx,h*sy]
        overlapping=[i for i,head in enumerate(segmentation['heads'])
                     if box[0]-.3*unit<head['center'][0]<box[0]+box[2]+.3*unit
                     and box[1]-.3*unit<head['center'][1]<box[1]+box[3]+.3*unit]
        if len(overlapping)!=1:continue
        proposals.append({'old_head_id':overlapping[0],'box':box,'new_centers':[list(map(float,p)) for p in centers],
                          'waist_to_lobe_ratio':ratio,'actual_scan_core_ink_support':support,
                          'segmentation_label':label})
    replaced={p['old_head_id']:p for p in proposals};heads=[]
    for i,head in enumerate(segmentation['heads']):
        if i not in replaced:heads.append({**head,'original_head_id':i});continue
        proposal=replaced[i]
        for center in proposal['new_centers']:
            heads.append({'center':center,'size':[proposal['box'][2],proposal['box'][3]/2],
                          'source':'two_lobes_in_segmentation_and_scan','original_merged_head_id':i})
    return {**segmentation,'heads':heads,'touching_head_splits':proposals,'expected_note_count_used':False}

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('case',type=Path);ap.add_argument('--masks',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()
    a=augment(args.case/'source.png',json.loads((args.case/'segmentation.json').read_text()),args.masks)
    args.out.parent.mkdir(parents=True,exist_ok=True);args.out.write_text(json.dumps(a,indent=2))
    print(json.dumps({'splits':len(a['touching_head_splits']),'old_heads':len(a['heads'])-len(a['touching_head_splits']),'new_heads':len(a['heads']),'proposals':a['touching_head_splits']},indent=2))
