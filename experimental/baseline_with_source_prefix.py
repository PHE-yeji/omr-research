"""Use the owning homr pipeline with an isolated source-proved prefix hook."""
import argparse,json,runpy,sys
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'experimental'),str(ROOT.parent/'homr'),str(ROOT/'scripts'),str(ROOT/'rhythm')]
from source_staff_prefix import read as prove
import homr.main as homr_main
import homr.staff_relations as relations
from homr.model import Staff,StaffPoint
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--pdf',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);args=ap.parse_args();current={};records=[];original_detect=homr_main.detect_single_staffs;original_merge=relations._merge_grand_staff
    def detect(path,config):
        single=original_detect(path,config);current['gray']=single.predictions.preprocessed;current['image']=path;return single
    def merge(upper,lower):
        gap=abs(upper.min_x-lower.min_x);u=float(np.median([upper.average_unit_size,lower.average_unit_size]))
        if gap<2*u or abs(upper.max_x-lower.max_x)>2*u:return original_merge(upper,lower)
        short,long=(upper,lower)if upper.min_x>lower.min_x else(lower,upper);gray=current['gray'];gray=cv2.cvtColor(gray,cv2.COLOR_BGR2GRAY)if gray.ndim==3 else gray;proof=prove(gray,short.min_x,long.min_x,short.grid[0].y,u);record={'image':str(current['image']),'upper_min_x':upper.min_x,'lower_min_x':lower.min_x,'unit':u,'proof':proof};records.append(record)
        if proof is None:
            (args.out/'source-prefix-audits.json').write_text(json.dumps(records,indent=2));return original_merge(upper,lower)
        xs=sorted({p.x for s in[upper,lower]for p in s.grid});grid=[]
        for x in xs:
            if x>min(upper.max_x,lower.max_x):continue
            yy=[]
            for staff in[upper,lower]:
                y=proof['actual_lines']if staff is short and x<short.min_x else[float(np.interp(x,[p.x for p in staff.grid],[p.y[i]for p in staff.grid]))for i in range(5)];yy.extend(y)
            grid.append(StaffPoint(x,yy,0))
        result=Staff(grid);result.symbols=upper.symbols+lower.symbols;result.is_grandstaff=True;record.update(new_min_x=result.min_x,source_samples_retained=len(grid));(args.out/'source-prefix-audits.json').write_text(json.dumps(records,indent=2));return result
    homr_main.detect_single_staffs=detect;relations._merge_grand_staff=merge
    try:
        sys.argv=[str(ROOT/'run_score.py'),'--pdf',str(args.pdf),'--out',str(args.out)];runpy.run_path(str(ROOT/'run_score.py'),run_name='__main__')
    finally:homr_main.detect_single_staffs=original_detect;relations._merge_grand_staff=original_merge
    (args.out/'source-prefix-audits.json').write_text(json.dumps(records,indent=2))
if __name__=='__main__':main()
