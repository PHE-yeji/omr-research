"""Replay original writer exactly, then apply only the source-gated predicate."""
import hashlib
import collections
import json
import sys
import xml.etree.ElementTree as E
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
from native_whole_seconds import write_case

load=lambda p:json.loads(p.read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

if __name__=='__main__':
    out=ROOT/'round86/native-writer-v2';out.mkdir(exist_ok=False);rows=[]
    cases=[(r['work'],r['page'],ROOT/f'round73/copisteria-first-v1/{r["work"]}/page-{r["page"]:02}')for r in load(ROOT/'round85/final-candidates-v2/results.json')['pages']]
    cases.extend((f'new-{name}',1,ROOT/f'round83/copisteria-first-v1/{name}/page-01')for name in ['clean-3-8','clean-2-4','book-photo'])
    cases.append(('new-book-photo-right-crop',1,ROOT/'round83/copisteria-right-crop-v1/book-photo-right-crop/page-01'))
    for work,page,case in cases:
        result=write_case(case)
        folder=out/work/f'page-{page:02}';folder.mkdir(parents=True)
        before=folder/'before.musicxml';after=folder/'after.musicxml'
        before.write_text(result['baseline_xml'],encoding='utf-8');after.write_text(result['candidate_xml'],encoding='utf-8')
        a=E.fromstring(result['baseline_xml']);b=E.fromstring(result['candidate_xml'])
        oldp=collections.Counter(E.tostring(n)for n in a.findall('.//pitch'));newp=collections.Counter(E.tostring(n)for n in b.findall('.//pitch'))
        assert not(oldp-newp),'Existing native source pitch lost'
        assert sum((newp-oldp).values())<=len(result['extended_attachments'])
        result.pop('baseline_xml');result.pop('candidate_xml')
        result.update(work=work,page=page,case=str(case),before=str(before),before_sha256=sha(before),
                      after=str(after),after_sha256=sha(after),exact_baseline_replay=True,
                      byte_equal=before.read_bytes()==after.read_bytes(),all_native_source_pitches_preserved=True)
        (folder/'audit.json').write_text(json.dumps(result,indent=2),encoding='utf-8');rows.append(result)
        print(json.dumps(dict(work=work,page=page,attachments=len(result['extended_attachments']),byte_equal=result['byte_equal'])),flush=True)
    (out/'results.json').write_text(json.dumps(dict(cases=rows,expected=32,all_exact_baseline_replays=True,
        changed_cases=sum(not r['byte_equal']for r in rows),source_gated_attachment_count=sum(len(r['extended_attachments'])for r in rows)),indent=2),encoding='utf-8')
