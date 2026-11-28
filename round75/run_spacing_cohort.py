"""Read all 184 existing source rows; retain every hypothesis and x map."""
import argparse
import hashlib
import json
import time
from pathlib import Path
import rapidocr
from source_lyric_spacing import recognize_row,engine

ROOT=Path(__file__).resolve().parents[1]
ROUND=ROOT/'round75'
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    a.out.mkdir(exist_ok=False)
    r=engine()
    model_path=Path(r.text_rec.session.session._model_path)
    files=[Path(__file__).resolve(),ROUND/'source_lyric_spacing.py',model_path]
    files+=list(Path(rapidocr.__file__).parent.rglob('*.py'))
    files+=list((ROOT/'round72/lyric-rows-v4').glob('*/page-*/rows.json'))
    files+=list((ROOT/'round72/pages').glob('*/page-*/source.png'))
    frozen=[{'path':str(p.resolve()),'sha256':sha(p)}for p in files]
    (a.out/'frozen-inputs.json').write_text(json.dumps(frozen,indent=2))
    records=[]
    for source in load(ROOT/'round72/page-inputs.json'):
        work,page=source['work'],source['page'];start=time.perf_counter()
        base=load(ROOT/f'round72/lyric-rows-v4/{work}/page-{page:02}/rows.json')
        folder=a.out/work/f'page-{page:02}';folder.mkdir(parents=True)
        rows=[]
        for i,row in enumerate(base['rows']):
            rows.append(recognize_row(source['image'],row,folder/f'row-{i:03}'))
        result={**base,'rows':rows,'spacing_experiment':True,'lyric_completeness_verified':False}
        (folder/'rows.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
        record={'work':work,'page':page,'rows':len(rows),'text_changes':sum(a['text']!=b['text']for a,b in zip(base['rows'],rows)),
            'old_cjk_count':sum('\u4e00'<=c<='\u9fff'for row in base['rows']for c in row['text']),
            'new_cjk_count':sum('\u4e00'<=c<='\u9fff'for row in rows for c in row['text']),
            'rows_path':str((folder/'rows.json').resolve()),'rows_sha256':sha(folder/'rows.json'),
            'seconds':round(time.perf_counter()-start,2)}
        records.append(record)
        (a.out/'progress.json').write_text(json.dumps(records,indent=2))
        print(json.dumps(record),flush=True)
    assert all(sha(r['path'])==r['sha256']for r in frozen)
    result={'pages':records,'pages_scanned':len(records),'rows_scanned':sum(r['rows']for r in records),
        'all_source_and_code_inputs_unchanged':True,'reference_used':False,'full_lyric_accuracy_verified':False}
    (a.out/'results.json').write_text(json.dumps(result,indent=2))
