"""Apply the same two-decoder typography checks to all184 source rows."""
import hashlib
import json
from pathlib import Path
import cv2
from source_literal_one import annotate

ROOT=Path(__file__).resolve().parents[1];ROUND=ROOT/'round76'
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

if __name__=='__main__':
    out=ROUND/'source-enriched-rows-v1';out.mkdir(exist_ok=False)
    files=[Path(__file__).resolve(),ROUND/'source_literal_one.py',ROUND/'source_lyric_corroboration.py',ROOT/'round75/source_spacing_positions.py']
    files+=list((ROUND/'repeated-glyph-rows-v1').glob('*/page-*/rows.json'))
    files+=list((ROOT/'round72/lyric-rows-v5-server').glob('*/page-*/rows.json'))
    frozen=[{'path':str(p),'sha256':sha(p)}for p in files]
    (out/'frozen-inputs.json').write_text(json.dumps(frozen,indent=2))
    records=[]
    for page in load(ROUND/'repeated-glyph-rows-v1/results.json')['pages']:
        folder=f'{page["work"]}/page-{page["page"]:02}';data=load(page['rows_path'])
        assert sha(data['source']['image'])==data['source']['sha256']
        gray=cv2.imread(data['source']['image'],0)
        other=load(ROOT/'round72/lyric-rows-v5-server'/folder/'rows.json')['rows']
        rows=annotate(data['rows'],gray,other)
        target=out/folder;target.mkdir(parents=True)
        (target/'rows.json').write_text(json.dumps({**data,'rows':rows},ensure_ascii=False,indent=2),encoding='utf-8')
        records.append({'work':page['work'],'page':page['page'],'rows':len(rows),
            'literal_one_supported_hypotheses':sum(len(r['source_literal_one_support'])for r in rows),
            'rows_path':str((target/'rows.json').resolve()),'rows_sha256':sha(target/'rows.json')})
    assert all(sha(r['path'])==r['sha256']for r in frozen)
    result={'pages':records,'literal_one_supported_hypotheses':sum(r['literal_one_supported_hypotheses']for r in records),
        'reference_used':False,'full_lyric_accuracy_verified':False}
    (out/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k!='pages'},indent=2))
