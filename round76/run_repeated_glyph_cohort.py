"""Scan every supplied page with the same source-exemplar rule."""
import hashlib
import json
from pathlib import Path
import cv2
from source_repeated_glyph_v2 import plan,apply

ROOT=Path(__file__).resolve().parents[1];ROUND=ROOT/'round76'
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

if __name__=='__main__':
    out=ROUND/'repeated-glyph-rows-v1';out.mkdir(exist_ok=False)
    files=[Path(__file__).resolve(),ROUND/'source_repeated_glyph_v2.py',ROUND/'source_lyric_corroboration.py',ROOT/'round75/source_spacing_positions.py']
    for folder in ['round76/corroborated-rows-v1','round72/lyric-rows-v5-server']:
        files+=list((ROOT/folder).glob('*/page-*/rows.json'))
    frozen=[{'path':str(p),'sha256':sha(p)}for p in files]
    (out/'frozen-inputs.json').write_text(json.dumps(frozen,indent=2))
    records=[]
    for page in load(ROUND/'corroborated-rows-v1/results.json')['pages']:
        folder=f'{page["work"]}/page-{page["page"]:02}';data=load(page['rows_path'])
        gray=cv2.imread(data['source']['image'],0);assert sha(data['source']['image'])==data['source']['sha256']
        original5=ROOT/'round72/lyric-rows-v5-server'/folder/'rows.json'
        p=plan(gray,data['rows'],load(original5)['rows']);rows=apply(data['rows'],p)
        target=out/folder;target.mkdir(parents=True)
        (target/'plan.json').write_text(json.dumps(p,ensure_ascii=False,indent=2),encoding='utf-8')
        (target/'rows.json').write_text(json.dumps({**data,'rows':rows,
            'repeat_plan':str((target/'plan.json').resolve()),'repeat_plan_sha256':sha(target/'plan.json')},ensure_ascii=False,indent=2),encoding='utf-8')
        record={'work':page['work'],'page':page['page'],'rows':len(rows),'exemplars':p['template_count'],
            'shape_proposals':len(p['proposals']),'shape_reviews':len(p['review']),
            'rows_path':str((target/'rows.json').resolve()),'rows_sha256':sha(target/'rows.json')}
        records.append(record);print(json.dumps(record),flush=True)
    assert all(sha(r['path'])==r['sha256']for r in frozen)
    result={'pages':records,'pages_scanned':len(records),'shape_proposals':sum(r['shape_proposals']for r in records),
        'reference_used':False,'full_lyric_accuracy_verified':False}
    (out/'results.json').write_text(json.dumps(result,indent=2))
