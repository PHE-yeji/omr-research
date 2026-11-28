"""Isolated source-prefix experiment. Does not mutate homr or production files."""
import argparse,copy,json,runpy,sys,cv2,numpy as np
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round48';sys.path[:0]=[str(OUT),str(ROOT.parent/'homr'),str(ROOT/'scripts'),str(ROOT/'rhythm')]
from source_staff_prefix import read as prove
import homr.main as main
import homr.staff_relations as relations
import homr.staff_parsing as parsing
from homr.model import Staff,StaffPoint
ap=argparse.ArgumentParser();ap.add_argument('--image',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);args=ap.parse_args();args.out.mkdir(exist_ok=False);current={};records=[];original_detect=main.detect_single_staffs;original_merge=relations._merge_grand_staff;original_prepare=parsing.prepare_staff_image
def detect(path,config):
    single=original_detect(path,config);current['gray']=single.predictions.preprocessed
    return single
def merge(upper,lower):
    gap=abs(upper.min_x-lower.min_x);u=float(np.median([upper.average_unit_size,lower.average_unit_size]))
    if gap<2*u:return original_merge(upper,lower)
    short,long=(upper,lower)if upper.min_x>lower.min_x else(lower,upper)
    if abs(upper.max_x-lower.max_x)>2*u:return original_merge(upper,lower)
    gray=current['gray'];gray=cv2.cvtColor(gray,cv2.COLOR_BGR2GRAY)if gray.ndim==3 else gray;proof=prove(gray,short.min_x,long.min_x,short.grid[0].y,u);record={'upper_min_x':upper.min_x,'lower_min_x':lower.min_x,'unit':u,'proof':proof};records.append(record);(args.out/'prefix-proofs.json').write_text(json.dumps(records,indent=2))
    if proof is None:return original_merge(upper,lower)
    # Keep both actual grids through the overlap, rather than dropping source
    # intervals merely because independent samples lack identical x values.
    xs=sorted({p.x for s in [upper,lower]for p in s.grid});grid=[]
    for x in xs:
        if x>min(upper.max_x,lower.max_x):continue
        yy=[]
        for staff in [upper,lower]:
            if staff is short and x<short.min_x:y=proof['actual_lines']
            else:y=[float(np.interp(x,[p.x for p in staff.grid],[p.y[i]for p in staff.grid]))for i in range(5)]
            yy.extend(y)
        grid.append(StaffPoint(x,yy,0))
    result=Staff(grid);result.symbols=upper.symbols+lower.symbols;result.is_grandstaff=True;record['new_min_x']=result.min_x;record['source_samples_retained']=len(grid);(args.out/'prefix-proofs.json').write_text(json.dumps(records,indent=2));return result
def prepare(debug,index,staff,image,regions):
    result=original_prepare(debug,index,staff,image,regions);cv2.imwrite(str(args.out/f'actual-transformer-canvas-{index}.png'),result[0]);return result
main.detect_single_staffs=detect;relations._merge_grand_staff=merge;parsing.prepare_staff_image=prepare
sys.argv=[str(ROOT/'run_score.py'),'--image',str(args.image),'--out',str(args.out/'baseline')];runpy.run_path(str(ROOT/'run_score.py'),run_name='__main__')
