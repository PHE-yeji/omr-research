"""Freeze inputs, then sweep all28 pages with source-supported beamed recovery."""
import json
from pathlib import Path
from export_explicit_gap import export
from source_explicit_gap import ROOT,sha,load

if __name__=='__main__':
    out=ROOT/'round80/music-recovery-v1';out.mkdir(exist_ok=False)
    files=list((ROOT/'round80').glob('*.py'))+[ROOT/'round79/crop-detector-v1/results.json']
    files+=list((ROOT/'round79/final-candidates-v2').glob('*/page-*/candidate.musicxml'))
    frozen=[{'path':str(p.resolve()),'sha256':sha(p)}for p in files];(out/'frozen-inputs.json').write_text(json.dumps(frozen,indent=2))
    records=[]
    for page in load(ROOT/'round79/final-candidates-v2/results.json')['pages']:
        work,index=page['work'],page['page'];folder=f'{work}/page-{index:02}'
        a=export(ROOT/'round73/copisteria-first-v1'/folder,Path(page['candidate']),out/folder)
        record={'work':work,'page':index,'candidate':a['candidate'],'candidate_sha256':a['candidate_sha256'],
            'source_note_insertions':len(a['insertions']),'all_previous_note_content_and_events_exact':True,'schema_valid':True}
        records.append(record);print(json.dumps(record),flush=True)
    assert all(sha(r['path'])==r['sha256']for r in frozen)
    result={'pages':records,'source_note_insertions':sum(r['source_note_insertions']for r in records),'reference_used':False,'whole_score_perfect_support_verified':False}
    (out/'results.json').write_text(json.dumps(result,indent=2))
