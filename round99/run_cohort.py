import argparse
import json
from pathlib import Path
from xml.etree import ElementTree as E
from recognize_page import export,ROOT,load

def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True)
    args=p.parse_args();args.out.mkdir(parents=True,exist_ok=False)
    pages=[]
    for page in load(ROOT/'round98/current-exports32-v2/results.json')['pages']:
        a=load(Path(page['candidate']).with_name('audit.json'))
        result=export(a['case'],a['candidate'],a['geometry_dir'],a['rows'],
                      args.out/page['work']/f'page-{page["page"]:02}')
        current=E.parse(result['candidate']).getroot()
        original=E.parse(a['candidate']).getroot()
        assert [E.tostring(x)for x in original.findall('.//lyric')]==[E.tostring(x)for x in current.findall('.//lyric')]
        record=dict(work=page['work'],page=page['page'],source=a['candidate'],
            candidate=result['candidate'],candidate_sha256=result['candidate_sha256'],
            new_notes=result['new_notes'],changes=result['changes'],
            lyric_nodes=result['lyric_nodes'],pitched_nodes=len(current.findall('.//pitch')))
        pages.append(record)
        (args.out/'progress.json').write_text(json.dumps(pages,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps(dict(work=page['work'],page=page['page'],new_source_notes=len(result['new_notes'])),ensure_ascii=False),flush=True)
    result=dict(pages=pages,pages_count=len(pages),new_source_notes=sum(len(p['new_notes'])for p in pages),
        pitched_nodes=sum(p['pitched_nodes']for p in pages),lyric_nodes=sum(p['lyric_nodes']for p in pages),
        full_lyric_accuracy_verified=False,whole_score_accuracy_verified=False,general_goal_complete=False)
    (args.out/'results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items()if k!='pages'}),flush=True)

if __name__=='__main__':main()
