import argparse,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];ap=argparse.ArgumentParser();ap.add_argument('--mode',choices=['controls','regression'],required=True);a=ap.parse_args()
source=(ROOT/f'round33/{"test_boundaries"if a.mode=="controls"else"regress_boundaries"}.py').read_text(encoding='utf-8').replace("str(ROOT/'round33')","str(ROOT/'scripts')").replace('from xml_boundaries import','from homr_xml_boundaries import').replace("ROOT/'round33/controls'","ROOT/'round33/production-controls'").replace("ROOT/'round33/regression'","ROOT/'round33/production-regression'")
exec(compile(source,str(ROOT/'round33/production_checks.py'),'exec'),{'__file__':str(ROOT/'round33/production_checks.py'),'__name__':'__main__'})
