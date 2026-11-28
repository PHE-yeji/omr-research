import argparse,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];ap=argparse.ArgumentParser();ap.add_argument('--mode',choices=['source','export'],required=True);ap.add_argument('--shard',type=int,default=0);a=ap.parse_args();file=ROOT/'round44'/('test_source_counterstem.py'if a.mode=='source'else'test_export.py');s=file.read_text(encoding='utf-8').replace("str(ROOT/'round44'),",'').replace("f'round44/source-controls-{a.shard}'","f'round44/production-source-controls-{a.shard}'").replace("ROOT/'round44/export-controls-v2'","ROOT/'round44/production-export-controls'")
if a.mode=='source':sys.argv=[str(file),'--shard',str(a.shard)]
exec(compile(s,str(file),'exec'),{'__file__':str(file),'__name__':'__main__'})
