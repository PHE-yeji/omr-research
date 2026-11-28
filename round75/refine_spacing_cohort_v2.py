"""Rebind every compacted text hypothesis to original ink, without new OCR."""
import hashlib
import json
from pathlib import Path
import cv2
from source_spacing_positions_v2 import refine_row

ROOT=Path(__file__).resolve().parents[1]
ROUND=ROOT/'round75'
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

if __name__=='__main__':
    out=ROUND/'spacing-rows-v3';out.mkdir(exist_ok=False)
    source=load(ROUND/'spacing-rows-v1/results.json')
    paths=[Path(__file__).resolve(),ROUND/'source_spacing_positions.py',ROUND/'source_spacing_positions_v2.py',ROUND/'spacing-rows-v1/results.json']
    paths+=list((ROUND/'spacing-rows-v1').glob('*/page-*/rows.json'))
    paths+=list((ROUND/'spacing-rows-v1').glob('*/page-*/row-*/source-x-columns.npy'))
    frozen=[{'path':str(p),'sha256':sha(p)}for p in paths]
    (out/'frozen-inputs.json').write_text(json.dumps(frozen,indent=2))
    records=[]
    for page in source['pages']:
        data=load(page['rows_path']);gray=cv2.imread(data['source']['image'],0)
        assert sha(data['source']['image'])==data['source']['sha256']
        rows=[refine_row(r,gray)for r in data['rows']]
        folder=out/page['work']/f'page-{page["page"]:02}';folder.mkdir(parents=True)
        (folder/'rows.json').write_text(json.dumps({**data,'rows':rows},ensure_ascii=False,indent=2),encoding='utf-8')
        record={'work':page['work'],'page':page['page'],'rows':len(rows),
            'bound_hypotheses':sum(len(s['characters'])for r in rows for s in r['segments']),
            'unanchored_hypotheses':sum(len(r['spacing_unanchored_characters'])for r in rows),
            'rows_path':str((folder/'rows.json').resolve()),'rows_sha256':sha(folder/'rows.json')}
        records.append(record)
    assert all(sha(r['path'])==r['sha256']for r in frozen)
    (out/'results.json').write_text(json.dumps({'pages':records,'reference_used':False,
        'source_ink_ownership_is_not_character_identity_proof':True,'full_lyric_accuracy_verified':False},indent=2))
    print(json.dumps({'pages':len(records),'rows':sum(r['rows']for r in records),
        'bound':sum(r['bound_hypotheses']for r in records),'unanchored':sum(r['unanchored_hypotheses']for r in records)},indent=2))
