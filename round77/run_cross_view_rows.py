"""Rebind and compare all184 source rows across both compacted OCR models."""
import hashlib
import json
from pathlib import Path
import cv2
from source_cross_view_rows import fuse_row

ROOT=Path(__file__).resolve().parents[1];ROUND=ROOT/'round77'
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

if __name__=='__main__':
    out=ROUND/'cross-view-rows-v1';out.mkdir(exist_ok=False)
    files=[Path(__file__).resolve(),ROUND/'source_cross_view_rows.py',ROUND/'source_positions.py',
        ROUND/'source_glyph_groups.py',ROUND/'source_literal_one_v2.py',ROOT/'round75/source_lyric_spacing.py']
    for f in ['round76/source-enriched-rows-v1','round75/spacing-rows-v1','round77/server-rows-v1']:
        files+=list((ROOT/f).glob('*/page-*/rows.json'))
    frozen=[{'path':str(p),'sha256':sha(p)}for p in files]
    (out/'frozen-inputs.json').write_text(json.dumps(frozen,indent=2))
    records=[]
    for page in load(ROUND/'server-rows-v1/results.json')['pages']:
        folder=f'{page["work"]}/page-{page["page"]:02}'
        base=load(ROOT/'round76/source-enriched-rows-v1'/folder/'rows.json')
        mobile=load(ROOT/'round75/spacing-rows-v1'/folder/'rows.json')
        server=load(ROUND/'server-rows-v1'/folder/'rows.json')
        assert sha(base['source']['image'])==base['source']['sha256']
        gray=cv2.imread(base['source']['image'],0);target=out/folder;target.mkdir(parents=True)
        assert len(base['rows'])==len(mobile['rows'])==len(server['rows'])
        rows=[fuse_row(b,m,s,gray,target/f'row-{i:03}')for i,(b,m,s)in enumerate(zip(base['rows'],mobile['rows'],server['rows']))]
        (target/'rows.json').write_text(json.dumps({**base,'rows':rows,'full_lyric_accuracy_verified':False},ensure_ascii=False,indent=2),encoding='utf-8')
        record={'work':page['work'],'page':page['page'],'rows':len(rows),
            'cross_view_decisions':sum(len(r['cross_view_decisions'])for r in rows),
            'cross_view_conflicts':sum(len(r['cross_view_reviews'])for r in rows),
            'supported_literal_one':sum(len(r['source_literal_one_support'])for r in rows),
            'rows_path':str((target/'rows.json').resolve()),'rows_sha256':sha(target/'rows.json')}
        records.append(record);print(json.dumps(record),flush=True)
    assert all(sha(r['path'])==r['sha256']for r in frozen)
    (out/'results.json').write_text(json.dumps({'pages':records,'source_rows':sum(r['rows']for r in records),
        'reference_used':False,'full_lyric_accuracy_verified':False},indent=2))
