import argparse,json
from pathlib import Path
import cv2,numpy as np

def scan(image,segmentation):
    gray=cv2.imread(str(image),0)
    staffs=segmentation['staffs']
    units=[np.mean(np.diff([p[1] for p in s['points'][0]['source_lines']])) for s in staffs]
    unit=float(np.median(units))
    ink=(gray<110).astype(np.uint8)*255
    contours,hierarchy=cv2.findContours(ink,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_SIMPLE)
    digits=[]
    if hierarchy is not None:
        for i,c in enumerate(contours):
            if hierarchy[0][i][3]!=-1:continue
            x,y,w,h=cv2.boundingRect(c)
            if not .7*unit<h<3.5*unit or not .3<w/h<1.5:continue
            child=hierarchy[0][i][2];holes=[]
            while child!=-1:
                if cv2.contourArea(contours[child])>=2:holes.append(cv2.boundingRect(contours[child]))
                child=hierarchy[0][child][0]
            if len(holes)==2:digits.append({'box':[x,y,w,h],'holes':holes})
    n,labels,stats,centers=cv2.connectedComponentsWithStats(ink)
    dots=[];mask=np.zeros_like(ink)
    for i,(x,y,w,h,area) in enumerate(stats[1:],1):
        if 2<=area and h<=.45*unit and .08*unit<=w<=3*unit:
            dots.append([int(x),int(y),int(w),int(h)])
            mask[labels==i]=255
    lines=cv2.HoughLinesP(mask,1,np.pi/1800,threshold=30,minLineLength=round(5*unit),maxLineGap=round(2.5*unit))
    result=[]
    if lines is not None:
        for x1,y1,x2,y2 in lines[:,0]:
            if x1>x2:x1,x2,y1,y2=x2,x1,y2,y1
            if x2==x1 or abs((y2-y1)/(x2-x1))>.06:continue
            near=[d for d in digits if x1-4*unit<d['box'][0]+d['box'][2]<x1+unit and abs(d['box'][1]-y1)<3*unit]
            result.append({'line':list(map(int,[x1,y1,x2,y2])),'digits':near})
    return {'unit':unit,'digits':digits,'lines':result}

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('case',type=Path);parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    data=scan(args.case/'source.png',json.loads((args.case/'segmentation.json').read_text()))
    args.out.parent.mkdir(parents=True,exist_ok=True);args.out.write_text(json.dumps(data,indent=2))
    print(json.dumps({'unit':data['unit'],'digit_count':len(data['digits']),
                       'seeded_lines':[x for x in data['lines'] if x['digits']]}))
