import argparse,json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_meter_glyphs import detect as legacy
from source_meter_numeric_words import detect
import cv2
ap=argparse.ArgumentParser();ap.add_argument('--shard',type=int,required=True);args=ap.parse_args();OUT=ROOT/f'round32/glyph-regression-{args.shard}';OUT.mkdir(exist_ok=True);records=json.loads((ROOT/'round18/prior-regression-final/results.json').read_text())[args.shard::2];rows=[]
for r in records:
    start=time.time();case=Path(r['source_baseline']);gray=cv2.imread(str(case/'source.png'),0);seg=json.loads((case/'segmentation.json').read_text());a=legacy(gray,seg);b=detect(gray,seg);key=lambda v:(v['staff_index'],v['numerator'],v['denominator'],round(v['x']));old=set(map(key,a['accepted']));new=set(map(key,b['accepted']));row={'case':r['case'],'old':sorted(old),'new':sorted(new),'removed':sorted(old-new),'added':sorted(new-old),'new_review_count':len(b['review']),'seconds':round(time.time()-start,2)};rows.append(row);(OUT/(r['case']+'.json')).write_text(json.dumps(b,indent=2));(OUT/'results.json').write_text(json.dumps({'completed':len(rows),'total':len(records),'rows':rows},indent=2));print(json.dumps(row),flush=True)
