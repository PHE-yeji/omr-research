"""A source glyph reclassified as 一 must not remain as the prior syllable's dash."""
import argparse
import copy
import importlib
import json
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--module');ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    a.out.mkdir(exist_ok=False)
    file=ROOT/'round76/lyric-additions-v3/jiewo/page-10/candidate.musicxml'
    audit=None
    if a.module:
        m=importlib.import_module(a.module);audit=m.export('jiewo',10,a.out/'candidate');file=Path(audit['candidate'])
    notes=list(ET.parse(file).getroot().iter('note'))
    checks=[{'name':'reclassified-source-one-is-not-duplicated-on-previous-syllable','passed':notes[8].findtext('lyric/text')=='我'and notes[9].findtext('lyric/text')=='一'}]
    if a.module:
        data=m.case_data('jiewo',10)
        doubled=copy.deepcopy(data);list(doubled['root'].iter('note'))[8].find('lyric/text').text='我——'
        checks.append({'name':'unowned-extra-dash-is-not-arbitrarily-stripped','passed':not m.propose(**doubled)})
        no_dash=copy.deepcopy(data)
        for r in no_dash['old_rows']:
            for s in r['segments']:
                for c in s['characters']:
                    if c['text']=='—':c['text']='_'
        checks.append({'name':'missing-owning-raw-ocr-dash-cannot-authorize-edit','passed':not m.propose(**no_dash)})
        erased=copy.deepcopy(data);erased['gray'][350:397,2020:2060]=255
        checks.append({'name':'erased-literal-one-source-cannot-authorize-edit','passed':not m.propose(**erased)})
        checks.append({'name':'music-events-remain-exact','passed':audit['all_actual_music_events_preserved']})
    output={'checks':checks,'all_passed':all(c['passed']for c in checks)}
    (a.out/'results.json').write_text(json.dumps(output,indent=2));print(json.dumps(output,indent=2));assert output['all_passed']
