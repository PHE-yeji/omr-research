"""Read a short rising slash physically crossing a small source stem."""
import cv2,numpy as np
def read(gray,head,source_stem,u):
    x=source_stem['x'];fy=source_stem['free_y'];hy=head['center'][1]
    if source_stem['direction']!='up':return None
    xa=max(0,round(x-1.2*u));xb=min(gray.shape[1],round(x+1.2*u));ya=max(0,round(fy-.4*u));yb=min(gray.shape[0],round(min(fy+1.8*u,hy-.8*u)))
    if xb-xa<1.5*u or yb-ya<.5*u:return None
    ink=(gray[ya:yb,xa:xb]<140).astype('uint8')*255;lines=cv2.HoughLinesP(ink,1,np.pi/720,threshold=max(5,round(.4*u)),minLineLength=round(.6*u),maxLineGap=round(.1*u));choices=[]
    if lines is None:return None
    for x1,y1,x2,y2 in lines[:,0]:
        x1+=xa;x2+=xa;y1+=ya;y2+=ya
        if x1>x2:x1,x2,y1,y2=x2,x1,y2,y1
        if x2-x1<.6*u:continue
        slope=(y2-y1)/(x2-x1);intercept=y1-slope*x1;cross=slope*x+intercept
        if not -1.8<slope<-.35 or not x1<x-.25*u or not x2>x+.25*u or not fy-.15*u<cross<fy+1.25*u:continue
        # Both off-stem arms must actually be ink supported. This excludes
        # the stem itself and a one-sided attached flag or slur fragment.
        tests=[]
        for side in [-1,1]:
            xx=x+side*np.linspace(.25*u,.55*u,9);yy=slope*xx+intercept;hits=[]
            for px,py in zip(xx,yy):
                a,b=round(px),round(py);hits.append(bool(np.any(gray[b-1:b+2,a-1:a+2]<140)))
            tests.append(float(np.mean(hits)))
        if min(tests)<.88:continue
        choices.append({'line':[int(x1),int(y1),int(x2),int(y2)],'slope':float(slope),'intercept':float(intercept),'stem_cross_y':float(cross),'off_stem_arm_support':tests})
    if not choices:return None
    choices.sort(key=lambda p:-abs(p['line'][2]-p['line'][0]))
    return {'source_box':[xa,ya,xb-xa,yb-ya],'slash':choices[0],'actual_source_pixels':True,'reference_used':False,'fixed_performance_duration_claimed':False}
