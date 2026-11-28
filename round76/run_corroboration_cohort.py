"""Corroborate every frozen original source baseline, without reference text."""
import hashlib
import json
from pathlib import Path
import cv2
from source_lyric_corroboration import fuse_row

ROOT=Path(__file__).resolve().parents[1];ROUND=ROOT/'round76'
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

if __name__=='__main__':
    out=ROUND/'corroborated-rows-v1';out.mkdir(exist_ok=False)
    files=[Path(__file__).resolve(),ROUND/'source_lyric_corroboration.py',ROOT/'round75/source_spacing_positions.py']
    for name in ['round75/spacing-rows-v3','round72/lyric-rows-v4','round72/lyric-rows-v5-server']:
        files+=list((ROOT/name).glob('*/page-*/rows.json'))
    frozen=[{'path':str(p),'sha256':sha(p)}for p in files]
    (out/'frozen-inputs.json').write_text(json.dumps(frozen,indent=2))
    records=[]
    for page in load(ROOT/'round75/spacing-rows-v3/results.json')['pages']:
        work,index=page['work'],page['page'];folder=f'{work}/page-{index:02}'
        data=load(page['rows_path']);gray=cv2.imread(data['source']['image'],0)
        assert sha(data['source']['image'])==data['source']['sha256']
        old4=load(ROOT/'round72/lyric-rows-v4'/folder/'rows.json')['rows']
        old5=load(ROOT/'round72/lyric-rows-v5-server'/folder/'rows.json')['rows']
        rows=[fuse_row(r,gray,old4,old5)for r in data['rows']]
        target=out/folder;target.mkdir(parents=True)
        inputs=[ROOT/'round75/spacing-rows-v3'/folder/'rows.json',ROOT/'round72/lyric-rows-v4'/folder/'rows.json',
            ROOT/'round72/lyric-rows-v5-server'/folder/'rows.json',Path(data['source']['image'])]
        result={**data,'rows':rows,'source_corroboration_inputs':[{'path':str(p),'sha256':sha(p)}for p in inputs]}
        (target/'rows.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
        record={'work':work,'page':index,'rows':len(rows),'corroborations':sum(len(r['source_ocr_corroborations'])for r in rows),
            'reviews':sum(len(r['source_ocr_corroboration_reviews'])for r in rows),'rows_path':str((target/'rows.json').resolve()),
            'rows_sha256':sha(target/'rows.json')}
        records.append(record)
    assert all(sha(r['path'])==r['sha256']for r in frozen)
    result={'pages':records,'total_rows':sum(r['rows']for r in records),'total_corroborations':sum(r['corroborations']for r in records),
        'total_reviews':sum(r['reviews']for r in records),'reference_used':False,'full_lyric_accuracy_verified':False}
    (out/'results.json').write_text(json.dumps(result,indent=2))
    print(json.dumps({k:v for k,v in result.items()if k!='pages'},indent=2))
