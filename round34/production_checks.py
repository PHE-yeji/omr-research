import argparse
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];ap=argparse.ArgumentParser();ap.add_argument('--mode',choices=['controls','regression'],required=True);a=ap.parse_args();path=ROOT/f'round34/{"test_header"if a.mode=="controls"else"regress_header"}.py';s=path.read_text(encoding='utf-8')
s=s.replace("str(ROOT/'round34')","str(ROOT/'scripts')").replace('from header_boundaries import','from homr_xml_boundaries import').replace("ROOT/'round34/controls'","ROOT/'round34/production-controls'").replace("ROOT/'round34/regression'","ROOT/'round34/production-regression'")
if a.mode=='controls':
    s=s.replace("prefix=prefix.replace(","prefix=prefix.replace('from header_boundaries import','from homr_xml_boundaries import').replace(\"str(ROOT/'round34')\",\"str(ROOT/'scripts')\").replace(")
exec(compile(s,str(path),'exec'),{'__file__':str(path),'__name__':'__main__'})
