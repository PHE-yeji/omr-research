import argparse
import json
from pathlib import Path
from isolated_glyphs import collect, engines, load, ROOT

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--out',required=True,type=Path)
    args = p.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    models = engines()
    pages = []
    for page in load(ROOT/'round97/current-exports32-v1/results.json')['pages']:
        audit = load(Path(page['candidate']).with_name('audit.json'))
        target = collect(audit['case'],audit['rows'],args.out/page['work']/f'page-{page["page"]:02}',models)
        record = dict(work=page['work'],page=page['page'],evidence=str(target.resolve()),
                      records=len(load(target)['records']))
        pages.append(record)
        print(json.dumps(record,ensure_ascii=False),flush=True)
        (args.out/'progress.json').write_text(json.dumps(pages,ensure_ascii=False,indent=2),encoding='utf-8')
    (args.out/'results.json').write_text(json.dumps(dict(pages=pages,total=sum(p['records']for p in pages)),ensure_ascii=False,indent=2),encoding='utf-8')

if __name__ == '__main__':
    main()
