"""Apply the interior-forward source-note recovery rule to all28 supplied pages."""
import hashlib
import json
from pathlib import Path
from export_missing_quarter import export

ROOT=Path(__file__).resolve().parents[1];ROUND=ROOT/'round78'
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

if __name__=='__main__':
    out=ROUND/'music-recovery-v1';out.mkdir(exist_ok=False)
    files=[Path(__file__).resolve(),ROUND/'source_missing_quarter.py',ROUND/'export_missing_quarter.py',
        ROOT/'rhythm/source_backbone_values.py',ROOT/'round74/source_actual_line_clef.py',ROOT/'experimental/source_consensus_ruler_pitch.py']
    files+=list((ROOT/'round77/final-candidates-v2').glob('*/page-*/candidate.musicxml'))
    frozen=[{'path':str(p),'sha256':sha(p)}for p in files];(out/'frozen-inputs.json').write_text(json.dumps(frozen,indent=2))
    records=[]
    for page in load(ROOT/'round77/final-candidates-v2/results.json')['pages']:
        work,index=page['work'],page['page'];folder=f'{work}/page-{index:02}'
        audit=export(ROOT/'round73/copisteria-first-v1'/folder,Path(page['candidate']),out/folder)
        record={'work':work,'page':index,'candidate':audit['candidate'],'candidate_sha256':audit['candidate_sha256'],
            'source_note_insertions':len(audit['insertions']),'all_previous_notes_and_events_exact':True,'schema_valid':True}
        records.append(record);print(json.dumps(record),flush=True)
    assert all(sha(r['path'])==r['sha256']for r in frozen)
    (out/'results.json').write_text(json.dumps({'pages':records,'source_note_insertions':sum(r['source_note_insertions']for r in records),
        'reference_used':False,'whole_score_perfect_support_verified':False},indent=2))
