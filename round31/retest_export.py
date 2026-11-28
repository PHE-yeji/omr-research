from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'round31/test_roles.py').read_text().replace("f'round31/controls-{args.shard}'","f'round31/controls-final-{args.shard}'")
exec(compile(source,str(ROOT/'round31/test_roles.py'),'exec'))
