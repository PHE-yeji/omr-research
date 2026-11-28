import json,sys
from pathlib import Path
import cv2,numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'scripts')]
from octave_lines import staff_lines
p=ROOT/'round20/first-inference/page-04';s=json.loads((p/'augmented-segmentation.json').read_text());u=json.loads((p/'beam-graph.json').read_text())['unit'];g=cv2.imread(str(ROOT/'round20/first-inference/baseline/page-04/source.png'),0);heads=[s['heads'][i]for i in [33,34,40]];x=float(np.mean([h['center'][0]for h in heads]));ys=[h['center'][1]for h in heads];xa,xb=round(x-2*u),round(x-.6*u);ya,yb=round(min(ys)-.5*u),round(max(ys)+.5*u);profile=[]
for j,row in enumerate(g[ya:yb,xa:xb]<140):
    px=np.flatnonzero(row);exclude=any(abs(ya+j-y)<=.15*u for y in staff_lines(s['staffs'][5],x));profile.append(None if exclude or not .07*u<=len(px)<=.65*u or px[-1]-px[0]>.65*u else float(np.mean(px)))
valid=[i for i,p in enumerate(profile)if p is not None];a=np.interp(np.arange(len(profile)),valid,[profile[i]for i in valid]);sm=gaussian_filter1d(a,max(1,.055*u));peaks,_=find_peaks(sm,distance=round(.35*u),prominence=.1*u);troughs,_=find_peaks(-sm,distance=round(.35*u),prominence=.1*u)
result={'fraction':len(valid)/len(profile),'peaks':peaks.tolist(),'troughs':troughs.tolist(),'periods':[float((b-a)/u)for a,b in zip(peaks,peaks[1:])]+[float((b-a)/u)for a,b in zip(troughs,troughs[1:])],'amplitude_spaces':float((np.quantile(sm,.95)-np.quantile(sm,.05))/u),'source_profile':sm.tolist()};(ROOT/'round27/arpeggio-profile-diagnostic.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k!='source_profile'},indent=2))
