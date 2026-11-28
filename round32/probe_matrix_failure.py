import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round32'));from multi_meter_glyphs import detect
import cv2
seg={'staffs':[{'points':[{'source_lines':[[x,y]for y in [60,80,100,120,140]]}for x in [20,320]]}],'heads':[]}
for name in ['Leland.otf-16-16.png','Leland.otf-24-16.png']:
    p=detect(cv2.imread(str(ROOT/'round32/controls'/name),0),seg);(ROOT/'round32'/('probe-'+name+'.json')).write_text(json.dumps(p,indent=2));print(name,json.dumps(p,indent=2))
