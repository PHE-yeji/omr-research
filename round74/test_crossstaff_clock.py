"""Full selected bass-system acceptance, before any source clock code."""
import argparse
import importlib.util
import json
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'round73'),str(ROOT.parent/'optimal-omr/scripts')]
from xml_events import analyze
ap=argparse.ArgumentParser();ap.add_argument('--legacy',action='store_true')
ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(exist_ok=False)
case=ROOT/'round73/copisteria-first-v1/jiewo/page-04'
base=ROOT/'round73/copisteria-lyric-candidates-v2/jiewo/page-04/candidate.musicxml'
seg=ROOT/'round72/homr-first-v1/jiewo/page-04/segmentation.json'
if a.legacy:
    candidate=base
else:
    from source_crossstaff_clock import plan
    from crossstaff_clock_export import apply
    p=plan(case,base,seg)
    (a.out/'plan.json').write_text(json.dumps(p,indent=2))
    candidate=a.out/'candidate.musicxml'
    audit=apply(p,base,candidate)
    (a.out/'audit.json').write_text(json.dumps(audit,indent=2))
reference=json.loads((ROOT/'round73/bass-lane-reference-v2.json').read_text())['cases'][0]['events']
events=analyze(candidate)[1]
observed=[{'bar_in_system':e['measure_index'],'step':e['step'],'alter':int(e['alter']),
    'octave':int(e['octave']),'onset':e['onset'],'duration':e['duration'],
    'grace':e['grace'],'rest':e['rest']}for e in events
    if e['part']==5 and int(e['staff'])==2 and e['measure_index']<=5 and not e['rest']]
checks=[{'name':'all17-source-bass-notes-pitch-and-time-exact','expected':reference,
         'observed':observed,'passed':observed==reference}]
if not a.legacy:
    checks.extend([{'name':'all-source-note-content-kept','passed':audit['all_source_note_content_preserved']},
                   {'name':'schema-valid','passed':audit['schema_valid']},
                   {'name':'only-source-proved-clocks-changed','passed':audit['only_proposed_clocks_changed']}])
result={'checks':checks,'all_passed':all(c['passed']for c in checks),
        'whole_score_perfect_support_verified':False}
(a.out/'results.json').write_text(json.dumps(result,indent=2))
print(json.dumps([{k:v for k,v in c.items()if k not in ['expected','observed']}for c in checks],indent=2))
assert result['all_passed']
