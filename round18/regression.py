"""Rebuild every old case with the current newly integrated partial pass."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'round14/rebuild_final_candidates.py').read_text()
source=source.replace('from source_cadenza import build,export_candidate','from source_cadenza import build,export_candidate\nfrom source_partial_groups import plan as partial_groups,apply as apply_partial_groups')
source=source.replace('apply_local(p,candidate,candidate);canonicalize(candidate,candidate);valid.assertValid',
    "apply_local(p,candidate,candidate)\n    p=partial_groups(case/'source.png',case/'source.musicxml',case/'tokens.json',ss,bb,g);a=apply_partial_groups(p,g,candidate,candidate)\n    (folder/'partial-source-groups-plan.json').write_text(json.dumps(p,indent=2));(folder/'partial-source-groups-audit.json').write_text(json.dumps(a,indent=2))\n    canonicalize(candidate,candidate);valid.assertValid")
assert 'p=partial_groups' in source
exec(compile(source,str(ROOT/'round14/rebuild_final_candidates.py'),'exec'))
