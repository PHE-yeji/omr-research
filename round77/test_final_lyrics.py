"""End-to-end additions bind real source text while retaining music exactly."""
import argparse
import importlib
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--module');ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    a.out.mkdir(exist_ok=False);checks=[]
    expected={'taohua':(2,[(0,'一')]),'chishui':(4,[(17,'一'),(94,'哪')]),
              'yingshanhong':(2,[(6,'呦'),(19,'呦')]),'jiewo':(5,[(59,'最')])}
    for w,(page,targets)in expected.items():
        f=ROOT/f'round76/final-candidates-v3/{w}/page-{page:02}/candidate.musicxml'
        audit=None
        if a.module:
            m=importlib.import_module(a.module);audit=m.export(w,page,a.out/w);f=Path(audit['candidate'])
        notes=list(ET.parse(f).getroot().iter('note'))
        for ordinal,text in targets:
            checks.append({'name':f'{w}-source-{text}-at-native-note-{ordinal}',
                'passed':any(l.findtext('text','').startswith(text)for l in notes[ordinal].findall('lyric'))})
        if audit:checks.append({'name':f'{w}-all-music-ties-slurs-and-old-lyrics-exact','passed':audit['all_previous_xml_nodes_exact']})
    result={'checks':checks,'all_passed':all(c['passed']for c in checks)}
    (a.out/'results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(result,ensure_ascii=False,indent=2));assert result['all_passed']
