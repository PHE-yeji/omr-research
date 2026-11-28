import argparse,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];ap=argparse.ArgumentParser();ap.add_argument('--mode',choices=['controls','regression'],required=True);ap.add_argument('--shard',type=int,default=0);a=ap.parse_args();file=ROOT/f'round41/{"test_quantized"if a.mode=="controls"else"regress"}.py';s=file.read_text(encoding='utf-8').replace("str(ROOT/'round41'),",'').replace("ROOT/'round41/controls'","ROOT/'round41/production-controls'").replace("f'round41/regression-{a.shard}'","f'round41/production-regression-{a.shard}'")
if a.mode=='regression':sys.argv=[str(file),'--shard',str(a.shard)]
exec(compile(s,str(file),'exec'),{'__file__':str(file),'__name__':'__main__'})
