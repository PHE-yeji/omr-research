from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'round32/test_meter.py').read_text().replace("sys.path.insert(0,str(ROOT/'round32'))","sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]").replace('from multi_meter_glyphs import detect','from source_meter_numeric_words import detect').replace('from multi_meter_context import match_start_token,run,validate_sources','from source_meter_context import match_start_token,run,validate_sources')
exec(compile(source,str(ROOT/'round32/test_meter.py'),'exec'))
