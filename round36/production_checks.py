import argparse
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];ap=argparse.ArgumentParser();ap.add_argument('--mode',choices=['controls','regression'],required=True);ap.add_argument('--shard',type=int,default=0);a=ap.parse_args();file=ROOT/f'round36/{"test_source_clock"if a.mode=="controls"else"regress_source_clock"}.py';s=file.read_text(encoding='utf-8').replace("str(ROOT/'round36')","str(ROOT/'rhythm')").replace('from export_alternating_clock import','from source_alternating_export import').replace("ROOT/'round36/controls'","ROOT/'round36/production-controls'").replace("f'round36/regression-{a.shard}'","f'round36/production-regression-{a.shard}'")
if a.mode=='regression':
    import sys
    sys.argv=[str(file),'--shard',str(a.shard)]
exec(compile(s,str(file),'exec'),{'__file__':str(file),'__name__':'__main__'})
