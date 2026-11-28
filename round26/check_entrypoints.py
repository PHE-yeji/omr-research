from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'round25/check_entrypoints.py').read_text(encoding='utf-8').replace("ROOT/'round25/entrypoints'","ROOT/'round26/entrypoints'").replace("'--source-beam-pitches']","'--source-beam-pitches','--source-stem-roles']").replace("ROOT/'round24/runner-page04/manifest.json'","ROOT/'round25/entrypoints/new-page-on/manifest.json'").replace("ROOT/'round24/entrypoint-regression'","ROOT/'round25/entrypoints'").replace("['--source-stem-roles']if enabled", "['--source-polyphonic-clock']if enabled").replace("new['source_stem_role_changes']","new['source_polyphonic_clock_changes']").replace('byte_identical_to_round24','byte_identical_to_round25')
exec(compile(source,str(ROOT/'round25/check_entrypoints.py'),'exec'))
