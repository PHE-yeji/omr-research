import hashlib,json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'round9')]
from voice_serialization import canonicalize
from run_checks import schema
out=ROOT/'round12/canonical-regression';out.mkdir(exist_ok=True);rows=[];valid=schema()
cases=[(r['case'],ROOT/'round12/short-regression'/r['case']/'candidate.musicxml')for r in json.loads((ROOT/'round12/short-regression/results.json').read_text())]
cases.append(('pathetique-frozen',ROOT/'round12/pathetique-independent-test/page-01/source.candidate.musicxml'))
files=sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py'))+[ROOT/'run_free_cadenza.py'];frozen=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in files];(out/'frozen.json').write_text(json.dumps(frozen,indent=2))
for name,source in cases:
    started=time.perf_counter();folder=out/name;folder.mkdir(exist_ok=True);a=canonicalize(source,folder/'candidate.musicxml');valid.assertValid(__import__('lxml').etree.parse(str(folder/'candidate.musicxml')))
    row={'case':name,'exact_symbolic_event_multiset_preserved':a['exact_symbolic_event_multiset_preserved'],'xsd_valid':True,
      'native_import_source_accuracy_claimed':False,'candidate_sha256':a['candidate_sha256'],'seconds':round(time.perf_counter()-started,2)}
    rows.append(row);(out/'results.json').write_text(json.dumps(rows,indent=2));print(json.dumps(row),flush=True)
assert all(hashlib.sha256(Path(x['path']).read_bytes()).hexdigest()==x['sha256']for x in frozen)
