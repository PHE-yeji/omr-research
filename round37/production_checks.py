import argparse,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];ap=argparse.ArgumentParser();ap.add_argument('--mode',choices=['controls','regression','matrix'],required=True);ap.add_argument('--shard',type=int,default=0);a=ap.parse_args();file=ROOT/f'round37/{dict(controls="test_staff",regression="regress_staff",matrix="test_clef_matrix")[a.mode]}.py';s=file.read_text(encoding='utf-8').replace("str(ROOT/'round37')","str(ROOT/'rhythm')").replace("ROOT/'round37/controls'","ROOT/'round37/production-controls'").replace("ROOT/'round37/clef-controls'","ROOT/'round37/production-clef-controls'")
if a.mode=='regression':sys.argv=[str(file),'--shard',str(a.shard),'--out',f'round37/production-regression-{a.shard}']
exec(compile(s,str(file),'exec'),{'__file__':str(file),'__name__':'__main__'})
