import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'round30/test_numbered_clock.py').read_text().replace("sys.path.insert(0,str(ROOT/'round30'))","sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]").replace('from numbered_clock import','from source_numbered_clock import').replace("f'round30/controls-{args.shard}'","f'round30/production-controls-{args.shard}'")
exec(compile(source,str(ROOT/'round30/test_numbered_clock.py'),'exec'))
