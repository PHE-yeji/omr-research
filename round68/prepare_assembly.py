"""Reuse the exact document assembly after independent unchanged page phases."""
import hashlib,json
from pathlib import Path
R=Path(__file__).resolve().parents[1];O=R/'round68';source=(O/'run_source_supported_lazy.py').read_text();header=source[:source.index('def main():')];suffix=source[source.index("    record['source_document_identity']=validate_sources(ordered);"):source.index("if __name__=='__main__':main()")];target=O/'assemble_recovery.py';assert not target.exists()
main='''def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.no_document_volta=False;a.no_document_ties=False;a.no_verified_tie_order=False;out=a.out.resolve()
    if out.exists()and any(out.iterdir()):ap.error('Use a new empty output directory')
    out.mkdir(parents=True,exist_ok=True);validator=schema();frozen=load(ROOT/'round68/assembly-stack-frozen-v1.json')
    def unchanged():assert all(sha(q['path'])==q['sha256']for q in frozen)
    unchanged();(out/'frozen-inputs.json').write_text(json.dumps(frozen,indent=2));baseline=load(ROOT/'round67/unseen-op48no1/first-inference/baseline/manifest.json');ordered=[];parts=[];record=None
    for page in range(1,7):
        folder=ROOT/'round68/op48-guarded-recovery-v1'if page==1 else ROOT/f'round68/op48-guarded-page-{page:02}-v1';m=load(folder/'manifest.json');rows=[q for q in m['pages']if q['page']==page];assert len(rows)==1
        if page!=1:assert m['page_phase_complete']and len(m['pages'])==1
        f=load(folder/'frozen-inputs.json');assert len(f)==(277 if page==1 else 278)and all(sha(q['path'])==q['sha256']for q in f)
        assert all({q['path']:q['sha256']for q in frozen}.get(q['path'])==q['sha256']for q in f)
        row=copy.deepcopy(rows[0]);assert sha(row['candidate'])==row['candidate_sha256'];assert Path(row['case']).resolve()==Path(baseline['pages'][page-1]['directory']).resolve();assert row['source_sha256']==baseline['pages'][page-1]['source_image_sha256'];validator.assertValid(etree.parse(row['candidate']))
        if record is None:record={k:v for k,v in m.items()if k!='pages'};record['pages']=[]
        record['pages'].append(row);ordered.append({'page':page,'case':row['case'],'candidate':row['candidate']});parts.append({'page':page,'page_manifest':str(folder/'manifest.json'),'candidate':row['candidate'],'candidate_sha256':row['candidate_sha256'],'input_entries':len(f)})
    record.update(independent_page_phases=parts,first_attempt_failed=True,recovery_after_first_run_failure=True,not_a_first_attempt_blind_success=True,reference_unread_during_all_recovery_phases=True);(out/'page-phase-assembly-inputs.json').write_text(json.dumps(parts,indent=2))
'''
s=header+main+suffix+"if __name__=='__main__':main()\n";compile(s,str(target),'exec');target.write_text(s);f=json.loads((O/'isolated-page-stack-frozen-v1.json').read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();assert all(sha(q['path'])==q['sha256']for q in f);f.append({'path':str(target),'sha256':sha(target)});assert len(f)==279;(O/'assembly-stack-frozen-v1.json').write_text(json.dumps(f,indent=2));print('Frozen 279 inputs for unchanged document assembly')
