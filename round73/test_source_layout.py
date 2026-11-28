"""Original-page controls for three previously concatenated complete pages."""
import json
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'round73/layout-controls-v1';OUT.mkdir(exist_ok=False)
controls={2:{'physical_staves':[4,4,3],'bar_columns':[4,3,5]},
          4:{'physical_staves':[3,4,4,4],'bar_columns':[4,4,4,4]},
          7:{'physical_staves':[3,4,4],'bar_columns':[5,6,6]}}
checks=[]
for page,expected in controls.items():
    c=ROOT/f'round73/copisteria-first-v1/chishui/page-{page:02}'
    layout=json.loads((c/'layout.json').read_text())
    counts=[len(s['staves'])for s in layout['systems']]
    columns=[1+max((max(v)for v in s['columns']if v),default=-1)for s in layout['systems']]
    part_counts=[len(p.findall('measure'))for p in ET.parse(c/'source.musicxml').getroot().findall('part')]
    checks += [
        {'name':f'page-{page}-source-system-staff-counts','observed':counts,
         'expected':expected['physical_staves'],'passed':counts==expected['physical_staves']},
        {'name':f'page-{page}-source-system-bar-columns','observed':columns,
         'expected':expected['bar_columns'],'passed':columns==expected['bar_columns']},
        {'name':f'page-{page}-export-has-parallel-parts','observed':part_counts,
         'expected':[sum(expected['bar_columns'])]*3,
         'passed':part_counts==[sum(expected['bar_columns'])]*3}]
result={'checks':checks,'all_passed':all(c['passed']for c in checks),
        'source_reference_basis':'manual inspection of the complete original pages before tests',
        'condensed_vs_hidden_vocal_role_identity_verified':False,
        'cross_system_role_identity_verified':False,'whole_score_correctness_verified':False}
(OUT/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
assert result['all_passed']
