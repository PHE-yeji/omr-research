import argparse,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];ap=argparse.ArgumentParser();ap.add_argument('--mode',choices=['controls','regression'],required=True);ap.add_argument('--shard',type=int,default=0);a=ap.parse_args()
file=ROOT/f'round39/{"test_contested"if a.mode=="controls"else"regress"}.py';s=file.read_text(encoding='utf-8').replace("str(ROOT/'round39'),",'').replace("ROOT/'round39/controls'","ROOT/'round39/production-controls'").replace("f'round39/regression-{a.shard}'","f'round39/production-regression-{a.shard}'")
if a.mode=='regression':sys.argv=[str(file),'--shard',str(a.shard)]
exec(compile(s,str(file),'exec'),{'__file__':str(file),'__name__':'__main__'})
