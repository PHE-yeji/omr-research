import argparse,json,sys,time
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round58'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_fast_flags import read as fast
from source_scaled_flags import read as original
from source_adjacent_whole import read as pair_read
ap=argparse.ArgumentParser();ap.add_argument('--up',type=int,required=True);a=ap.parse_args();OUT=ROOT/f'round58/fast-flag-controls-{a.up}-v2';OUT.mkdir(exist_ok=False);u=20.;staff={'points':[{'source_lines':[[x,y]for y in [270,290,310,330,350]]}for x in [100,550]]};records=[]
seed=cv2.imread(str(ROOT/f'round56/flag-exclusion-{a.up}/Bravura.otf_0.75_level1.png'),0);pair=pair_read(seed,{'center':[265,400],'size':[52,20]},u);assert pair;h=next(b['head']for b in pair['bodies']if b['kind']=='filled')
for path in sorted((ROOT/f'round56/flag-exclusion-{a.up}').glob('*.png')):
    g=cv2.imread(str(path),0);t=time.time();aa=original(g,h,staff,u,bool(a.up));bb=fast(g,h,staff,u,bool(a.up));passed=aa==bb;row={'name':path.name,'passed':passed,'seconds':time.time()-t};records.append(row);(OUT/'progress.json').write_text(json.dumps(records,indent=2));print(json.dumps(row),flush=True)
    if not passed:(OUT/(path.stem+'.json')).write_text(json.dumps({'old':aa,'new':bb},indent=2))
    assert passed,row
assert len(records)==36
(OUT/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'records':records},indent=2))
