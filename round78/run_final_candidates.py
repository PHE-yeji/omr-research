"""All28 final outputs after reversible source-punctuation ownership repair."""
import hashlib
import json
from pathlib import Path
from reclassify_recovered_punctuation import export
ROOT=Path(__file__).resolve().parents[1];ROUND=ROOT/'round78'
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

if __name__=='__main__':
    out=ROUND/'final-candidates-v4';out.mkdir(exist_ok=False)
    files=[Path(__file__).resolve(),ROUND/'reclassify_recovered_punctuation.py']
    files+=list((ROUND/'final-candidates-v3').glob('*/page-*/candidate.musicxml'))
    files+=list((ROUND/'final-candidates-v3').glob('*/page-*/audit.json'))
    files+=list((ROUND/'tight-rows-v2').glob('*/page-*/rows.json'))
    frozen=[{'path':str(p),'sha256':sha(p)}for p in files];(out/'frozen-inputs.json').write_text(json.dumps(frozen,indent=2))
    records=[]
    for page in load(ROUND/'final-candidates-v3/results.json')['pages']:
        work,index=page['work'],page['page'];folder=f'{work}/page-{index:02}';audit=export(work,index,out/folder)
        earlier=load(ROUND/'final-candidates-v1'/folder/'audit.json')
        records.append({**page,'candidate':audit['candidate'],'candidate_sha256':audit['candidate_sha256'],
            'new_lyric_candidates':page['new_lyric_candidates']+len(earlier['additions']),
            'source_punctuation_corrections':len(audit['lyric_text_corrections'])})
    assert all(sha(r['path'])==r['sha256']for r in frozen)
    (out/'results.json').write_text(json.dumps({'pages':records,'new_source_notes':sum(r['source_note_insertions']for r in records),
        'new_lyric_candidates':sum(r['new_lyric_candidates']for r in records),
        'source_punctuation_corrections':sum(r['source_punctuation_corrections']for r in records),
        'reference_used':False,'whole_score_perfect_support_verified':False,'full_lyric_accuracy_verified':False},indent=2))
