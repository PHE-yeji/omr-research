import argparse
import json
from pathlib import Path
from xml.etree import ElementTree as E
from recognize_page import export
from isolated_glyphs import ROOT,load

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    args = p.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    evidence = {(p['work'],p['page']):p['evidence']for p in load(ROOT/'round98/source-glyph-evidence32-v2/results.json')['pages']}
    pages = []
    for page in load(ROOT/'round97/current-exports32-v1/results.json')['pages']:
        a = load(Path(page['candidate']).with_name('audit.json'))
        result = export(a['case'],a['candidate'],a['geometry_dir'],a['rows'],evidence[page['work'],page['page']],
                        args.out/page['work']/f'page-{page["page"]:02}')
        current = E.parse(result['candidate']).getroot()
        old = E.parse(a['candidate']).getroot()
        ids = {l['id']for l in result['additions']}
        for note in current.findall('.//note'):
            for lyric in note.findall('lyric'):
                if lyric.get('id')in ids:note.remove(lyric)
        assert E.tostring(current)==E.tostring(old)
        record = dict(work=page['work'],page=page['page'],source=a['candidate'],
            candidate=result['candidate'],candidate_sha256=result['candidate_sha256'],
            new_lyrics=result['additions'],lyric_nodes=result['lyric_nodes'],all_existing_music_and_lyrics_exact=True)
        pages.append(record)
        (args.out/'progress.json').write_text(json.dumps(pages,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps(dict(work=page['work'],page=page['page'],new_lyrics=[(l['source_row_id'],l['text'])for l in result['additions']]),ensure_ascii=False),flush=True)
    result = dict(pages=pages,new_lyrics=sum(len(p['new_lyrics'])for p in pages),lyric_nodes=sum(p['lyric_nodes']for p in pages),
                  whole_score_accuracy_verified=False,full_lyric_accuracy_verified=False,general_goal_complete=False)
    (args.out/'results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items()if k!='pages'}),flush=True)

if __name__ == '__main__':
    main()
