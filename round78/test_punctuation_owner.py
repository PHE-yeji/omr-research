"""Restoring 哪 must move its actual same OCR period off the preceding 人."""
import argparse
import importlib
import json
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--module');ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    a.out.mkdir(exist_ok=False)
    file=ROOT/'round78/final-candidates-v3/chishui/page-05/candidate.musicxml';audit=None
    if a.module:
        m=importlib.import_module(a.module);audit=m.export('chishui',5,a.out/'candidate');file=Path(audit['candidate'])
    notes=list(ET.parse(file).getroot().iter('note'))
    checks=[{'name':'same-source-period-occurs-after-na-and-not-also-after-ren','passed':notes[17].findtext('lyric/text')=='人'and notes[21].findtext('lyric/text')=='哪。'}]
    if audit:checks.append({'name':'all-source-note-values-clocks-and-other-xml-preserved','passed':audit['all_other_xml_fields_preserved']})
    result={'checks':checks,'all_passed':all(c['passed']for c in checks)}
    (a.out/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));assert result['all_passed']
