import json,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round22'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from flag_values import read
s=json.loads((ROOT/'round22/lobe-geometry/segmentation.json').read_text());b=json.loads((ROOT/'round22/lobe-geometry/beams.json').read_text());im=cv2.imread(str(ROOT/'round20/first-inference/baseline/page-04/source.png'),0)
for i,h in enumerate(s['heads']):
    if 1850<h['center'][0]<1885 and 1350<h['center'][1]<1830:
        si=2 if h['center'][1]<1500 else 3;p=read(im,h,s['staffs'][si],b['unit'],True);print(i,h['center'],p)
