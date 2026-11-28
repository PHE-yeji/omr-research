import argparse,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];ap=argparse.ArgumentParser();ap.add_argument('--mode',choices=['shared-controls','shared-regression','volta-controls','volta-regression'],required=True);ap.add_argument('--shard',type=int,default=0);a=ap.parse_args()
if a.mode.startswith('shared'):
    file=ROOT/f'round38/{"test_shared_clock"if a.mode.endswith("controls")else"regress_shared"}.py';s=file.read_text(encoding='utf-8').replace("str(ROOT/'round38')","str(ROOT/'rhythm')").replace('from export_shared_clock import','from source_shared_export import').replace("ROOT/'round38/controls'","ROOT/'round38/production-shared-controls'").replace("f'round38/regression-{a.shard}'","f'round38/production-shared-regression-{a.shard}'")
else:
    file=ROOT/f'round35/{"test_volta"if a.mode.endswith("controls")else"regress_volta"}.py';s=file.read_text(encoding='utf-8').replace("str(ROOT/'round35')","str(ROOT/'rhythm')").replace("ROOT/'round35/controls'","ROOT/'round38/production-volta-controls'").replace("ROOT/'round35/regression'","ROOT/'round38/production-volta-regression'")
if a.mode.endswith('regression'):sys.argv=[str(file),'--shard',str(a.shard)]
exec(compile(s,str(file),'exec'),{'__file__':str(file),'__name__':'__main__'})
