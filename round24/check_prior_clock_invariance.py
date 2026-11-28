"""Keep the original high-ledger control aimed at a high-ledger proposal."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'round23/check_production_invariance.py').read_text(encoding='utf-8')
source=source.replace("ROOT/'round23/production-invariance'","ROOT/'round24/prior-clock-invariance-final'")
source=source.replace("exec(compile(source,", "source=source.replace(\"edit=pp['proposals'][0]\",\"edit=next(r for r in pp['proposals'] if len(r['geometry']['evidence'].get('ledger_strokes',[]))>=2)\");exec(compile(source,")
exec(compile(source,str(ROOT/'round23/check_production_invariance.py'),'exec'))
