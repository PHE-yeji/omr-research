import argparse,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];ap=argparse.ArgumentParser();ap.add_argument('--mode',choices=['source','export','dot'],required=True);ap.add_argument('--page',type=int,default=1);a=ap.parse_args();file=ROOT/'round45'/({'source':'test_rest_source.py','export':'test_rest_export.py','dot':'test_dot_veto.py'}[a.mode]);s=file.read_text(encoding='utf-8').replace("str(ROOT/'round45'),",'').replace("f'round45/source-controls-v3-page{args.page}'","f'round45/production-source-controls-page{args.page}'").replace("ROOT/'round45/export-controls'","ROOT/'round45/production-export-controls'").replace("ROOT/'round45/dot-controls-v5'","ROOT/'round45/production-dot-controls'")
if a.mode=='source':sys.argv=[str(file),'--page',str(a.page)]
exec(compile(s,str(file),'exec'),{'__file__':str(file),'__name__':'__main__'})
