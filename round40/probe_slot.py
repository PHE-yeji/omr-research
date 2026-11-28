import json
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];g=cv2.imread(str(ROOT/'round39/entrypoint-final/baseline/page-02/source.png'),0)
cv2.imwrite(str(ROOT/'round40/new-carry-slot.png'),cv2.resize(g[416:490,930:994],None,fx=7,fy=7,interpolation=cv2.INTER_NEAREST))
for y in range(430,480):
    if (g[y,957:966]<130).any():print(y,''.join('#'if v<130 else'.'for v in g[y,957:966]))
