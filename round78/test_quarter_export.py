"""Recovered source note replaces only owning forward, leaving later clocks exact."""
import argparse
import importlib
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/'optimal-omr/scripts'))
from xml_events import analyze

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--module');ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    a.out.mkdir(exist_ok=False);case=ROOT/'round73/copisteria-first-v1/jiewo/page-06'
    file=ROOT/'round77/final-candidates-v2/jiewo/page-06/candidate.musicxml';audit=None
    if a.module:
        m=importlib.import_module(a.module);audit=m.export(case,file,a.out/'candidate');file=Path(audit['candidate'])
    events=analyze(file)[1]
    found=[e for e in events if e['part']==4 and e['measure_index']==1 and e['onset']=='1'and e['step']=='C'and e['alter']=='-1'and e['octave']=='3'and e['duration']=='1']
    checks=[{'name':'actual-final-xml-contains-source-supported-missing-quarter','passed':len(found)==1}]
    if audit:
        checks.append({'name':'all-old-note-fields-and-event-times-remain-exact','passed':audit['all_previous_note_content_and_events_exact']})
        checks.append({'name':'only-owning-forward-replaced-by-one-note','passed':audit['reverse_forward_restoration_exact']})
    result={'checks':checks,'all_passed':all(c['passed']for c in checks)}
    (a.out/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));assert result['all_passed']
