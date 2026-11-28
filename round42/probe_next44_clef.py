import json
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round42';context=json.loads((OUT/'clef-context.json').read_text());r=next(r for r in context['by_staff']['6']if r['token_index']==364);g=cv2.imread(str(ROOT/'round41/entrypoint-final/baseline/page-03/source.png'),0);x,y,w,h=r['source_search_box'];cv2.imwrite(str(OUT/'next-source44-mid-clef.png'),cv2.resize(g[y:y+h,x:x+w],None,fx=3,fy=3,interpolation=cv2.INTER_NEAREST));(OUT/'next-source44-mid-clef.json').write_text(json.dumps(r,indent=2));print(json.dumps({k:r[k]for k in ['accepted','sign','iou','margin','source_search_box','token_index']}))
