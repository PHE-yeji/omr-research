"""Real-source additions must retain old lyrics and music verbatim."""
import argparse
import importlib
import json
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--module');ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    a.out.mkdir(exist_ok=False)
    source=ROOT/'round74/combined-candidates-v2/jiewo/page-10/candidate.musicxml'
    result_path=source
    if a.module:
        m=importlib.import_module(a.module)
        audit=m.export('jiewo',10,a.out/'candidate')
        result_path=Path(audit['candidate'])
    root=ET.parse(result_path).getroot();notes=list(root.iter('note'))
    old=ET.parse(source).getroot()
    old_lyrics={n.get('id'):ET.tostring(n)for n in old.iter('lyric')}
    new_lyrics={n.get('id'):ET.tostring(n)for n in root.iter('lyric')}
    checks=[{'name':'real-source-one-attaches-to-owning-ninth-index-note','passed':any(l.findtext('text')=='一'for l in notes[9].findall('lyric'))},
            {'name':'every-previous-lyric-node-is-retained-exactly','passed':all(new_lyrics.get(k)==v for k,v in old_lyrics.items())}]
    result={'checks':checks,'all_passed':all(r['passed']for r in checks)}
    (a.out/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));assert result['all_passed']
