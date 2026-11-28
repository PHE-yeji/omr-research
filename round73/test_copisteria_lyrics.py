"""Source-positioned lyric integration must preserve every base music event."""
import argparse
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/'optimal-omr/scripts'))
from xml_events import analyze
ap=argparse.ArgumentParser()
ap.add_argument('--legacy',action='store_true')
ap.add_argument('--out',type=Path,required=True)
a=ap.parse_args();a.out.mkdir(exist_ok=False)
base=ROOT/'round73/source-pitch-candidates-v1/taohua/page-01/candidate.musicxml'
checks=[]
if a.legacy:
    candidate=base
else:
    from copisteria_lyrics import export
    audit=export(ROOT/'round73/copisteria-first-v1/taohua/page-01',base,
        ROOT/'round72/lyric-rows-v4/taohua/page-01/rows.json',a.out/'export')
    candidate=Path(audit['candidate'])
    checks.extend([{'name':'source-music-events-exact','passed':analyze(candidate)==analyze(base)},
                   {'name':'schema-valid','passed':audit['schema_valid']},
                   {'name':'reverse-remove-restores-base','passed':audit['reverse_restoration_exact']},
                   {'name':'piano-and-watermark-rows-not-sung','passed':all(c['role']['grandstaff']is False for c in audit['plan']['proposals'])}])
root=ET.parse(candidate).getroot()
checks.append({'name':'two-verses-on-source-first-sung-note',
    'passed':any({(l.get('number'),l.findtext('text'))for l in n.findall('lyric')} >= {('1','正'),('2','四')}for n in root.iter('note'))})
result={'checks':checks,'all_passed':all(c['passed']for c in checks),'source_text_accuracy_verified':False}
(a.out/'results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(result,ensure_ascii=False,indent=2));assert result['all_passed']
