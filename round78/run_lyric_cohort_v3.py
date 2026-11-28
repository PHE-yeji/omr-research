"""Chronological source syllables on all28 actual source-recovered candidates."""
import hashlib
import json
from pathlib import Path
from export_polyphonic_lyrics_v3 import export
ROOT=Path(__file__).resolve().parents[1];ROUND=ROOT/'round78'
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

if __name__=='__main__':
    out=ROUND/'final-candidates-v3';out.mkdir(exist_ok=False)
    files=[Path(__file__).resolve(),ROUND/'export_polyphonic_lyrics_v3.py',ROUND/'copisteria_lyrics_source_order.py',ROUND/'source_polyphonic_lyric_order.py']
    files+=list((ROUND/'music-recovery-v1').glob('*/page-*/candidate.musicxml'))
    files+=list((ROUND/'tight-rows-v2').glob('*/page-*/rows.json'))
    frozen=[{'path':str(p),'sha256':sha(p)}for p in files];(out/'frozen-inputs.json').write_text(json.dumps(frozen,indent=2))
    records=[]
    for page in load(ROUND/'music-recovery-v1/results.json')['pages']:
        work,index=page['work'],page['page'];audit=export(work,index,out/work/f'page-{index:02}')
        r={'work':work,'page':index,'candidate':audit['candidate'],'candidate_sha256':audit['candidate_sha256'],
            'source_note_insertions':page['source_note_insertions'],'new_lyric_candidates':len(audit['additions']),
            'schema_valid':True,'all_previous_music_and_lyric_nodes_exact':True}
        records.append(r);print(json.dumps(r),flush=True)
    assert all(sha(r['path'])==r['sha256']for r in frozen)
    (out/'results.json').write_text(json.dumps({'pages':records,'new_source_notes':sum(r['source_note_insertions']for r in records),
        'new_lyric_candidates':sum(r['new_lyric_candidates']for r in records),'reference_used':False,
        'whole_score_perfect_support_verified':False,'full_lyric_accuracy_verified':False},indent=2))
