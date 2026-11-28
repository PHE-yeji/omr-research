"""Independent partitions of actual production source inference, not plan replay."""
import argparse
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];ap=argparse.ArgumentParser();ap.add_argument('--shard',type=int,required=True);args=ap.parse_args();assert args.shard in [0,1,2]
source=(ROOT/'round27/regress_clock.py').read_text(encoding='utf-8').replace("sys.path.insert(0,str(ROOT/'round27'))","sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]").replace('from anchor_source_clock import','from source_anchor_clock import').replace("ROOT/'round27/old-regression'",f"ROOT/'round27/production-source-shard{args.shard}'")
source=source.replace("rows=[]\nfor record in records:",f"records=records[{args.shard}::3];rows=[]\nfor record in records:")
# Let the source runner own its own ordinary --out arguments.
import sys
sys.argv=[sys.argv[0]]
exec(compile(source,str(ROOT/'round27/regress_clock.py'),'exec'))
