"""A source-shape hypothesis needs an honest score type and owning lyric slot."""
import argparse
import importlib
import json
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--module');ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    a.out.mkdir(exist_ok=False)
    file=ROOT/'round76/lyric-additions-v1/chishui/page-02/candidate.musicxml'
    audit=None
    if a.module:
        module=importlib.import_module(a.module);audit=module.export('chishui',2,a.out/'candidate');file=Path(audit['candidate'])
    notes=list(ET.parse(file).getroot().iter('note'))
    checks=[{'name':'source-lai-is-exported-at-owning-chord-root','passed':any(l.findtext('text','').startswith('唻')for l in notes[111].findall('lyric'))}]
    if audit:
        proposals=[r for r in audit['additions']if r['text'].startswith('唻')and r['note_ordinal_with_rests']==111]
        checks.append({'name':'shape-decision-is-not-presented-as-high-target-ocr-confidence','passed':len(proposals)==1 and proposals[0]['ocr_confidence']==0 and bool(proposals[0].get('source_repeat_match'))})
    output={'checks':checks,'all_passed':all(c['passed']for c in checks)}
    (a.out/'results.json').write_text(json.dumps(output,indent=2));print(json.dumps(output,indent=2));assert output['all_passed']
