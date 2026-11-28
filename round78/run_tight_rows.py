"""Reread every source row where a font band can be derived from actual glyphs."""
import hashlib
import json
from pathlib import Path
import cv2
from source_tight_text_band_v2 import refine
ROOT=Path(__file__).resolve().parents[1];ROUND=ROOT/'round78'
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

if __name__=='__main__':
    out=ROUND/'tight-rows-v1';out.mkdir(exist_ok=False)
    files=[Path(__file__).resolve(),ROUND/'source_tight_text_band_v2.py',ROOT/'round75/source_lyric_spacing.py',ROOT/'round77/source_glyph_groups.py',ROOT/'round77/source_literal_one_v2.py']
    files+=list((ROOT/'round77/cross-view-rows-v2').glob('*/page-*/rows.json'))
    frozen=[{'path':str(p),'sha256':sha(p)}for p in files];(out/'frozen-inputs.json').write_text(json.dumps(frozen,indent=2))
    records=[]
    for page in load(ROOT/'round77/cross-view-rows-v2/results.json')['pages']:
        folder=f'{page["work"]}/page-{page["page"]:02}';data=load(page['rows_path'])
        assert sha(data['source']['image'])==data['source']['sha256'];gray=cv2.imread(data['source']['image'],0)
        target=out/folder;target.mkdir(parents=True)
        rows=[refine(gray,row,target/f'row-{i:03}')for i,row in enumerate(data['rows'])]
        (target/'rows.json').write_text(json.dumps({**data,'rows':rows},ensure_ascii=False,indent=2),encoding='utf-8')
        record={'work':page['work'],'page':page['page'],'rows':len(rows),
            'font_band_derived_rows':sum('tight_band_views'in r for r in rows),
            'rows_path':str((target/'rows.json').resolve()),'rows_sha256':sha(target/'rows.json')}
        records.append(record);print(json.dumps(record),flush=True)
        (out/'progress.json').write_text(json.dumps(records,indent=2))
    assert all(sha(r['path'])==r['sha256']for r in frozen)
    (out/'results.json').write_text(json.dumps({'pages':records,'reference_used':False,'full_lyric_accuracy_verified':False},indent=2))
