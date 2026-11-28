from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'round31/test_roles.py').read_text().replace("sys.path.insert(0,str(ROOT/'round31'))","sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]").replace('from physical_roles import plan','from source_physical_role_clock import plan').replace('from export_roles import apply,identity','from source_physical_role_export import apply,identity').replace("f'round31/controls-{args.shard}'","f'round31/production-controls-final-{args.shard}'")
exec(compile(source,str(ROOT/'round31/test_roles.py'),'exec'))
