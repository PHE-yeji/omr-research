"""Split independent page phases without changing any recognition operation."""
import hashlib,json
from pathlib import Path
R=Path(__file__).resolve().parents[1];O=R/'round68';target=O/'run_guarded_page.py';assert not target.exists();s=(O/'run_source_supported_lazy.py').read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a));s=s.replace(a,b)
replace("ap.add_argument('--cached-masks',type=Path);a=ap.parse_args()","ap.add_argument('--cached-masks',type=Path);ap.add_argument('--page',type=int,required=True);a=ap.parse_args()")
replace("{ROOT/'run_source_supported.py',Path(__file__).resolve(),","{ROOT/'run_source_supported.py',ROOT/'round68/run_source_supported_lazy.py',Path(__file__).resolve(),")
replace("    for source in baseline['pages']:","    assert a.page in [q['page']for q in baseline['pages']]\n    for source in [q for q in baseline['pages']if q['page']==a.page]:")
replace("    record['source_document_identity']=validate_sources(ordered);", "    record['page_phase_complete']=True;unchanged();(out/'manifest.json').write_text(json.dumps(record,indent=2));return\n    record['source_document_identity']=validate_sources(ordered);")
compile(s,str(target),'exec');target.write_text(s);old=json.loads((O/'isolated-lazy-stack-frozen-v1.json').read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();assert all(sha(q['path'])==q['sha256']for q in old);freeze=old+[{'path':str(target),'sha256':sha(target)}];(O/'isolated-page-stack-frozen-v1.json').write_text(json.dumps(freeze,indent=2));print('Frozen 278-input page workers; page operations unchanged')
