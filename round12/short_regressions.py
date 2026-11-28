"""Run short-octave source reader on30 prior pages and corrected Moonlight."""
import hashlib,json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'round9')]
from short_octave_source import plan,apply
from run_checks import schema
out=ROOT/'round12/short-regression';out.mkdir(exist_ok=True);rows=[];valid=schema()
files=sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py'))+[ROOT/'run_free_cadenza.py'];frozen=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in files]
(out/'frozen.json').write_text(json.dumps(frozen,indent=2))
cases=[]
for p in (ROOT/'round12/regression').glob('*/plan.json'):
    clock=json.loads(p.read_text());case=Path(clock['primary']).parent;name=p.parent.name
    if name.startswith('op53-'):cache=next(Path(r['candidate']).parent for r in json.loads((ROOT/'round11/op53-resumed-pages.json').read_text())if name==f'op53-page-{r["page"]:02}')
    else:
        mapping={'arabesque':'round9/arabesque-independent-test/page-01','op27':'round8/op27-independent-test/page-06','nocturne':'round7/nocturne-independent-test/page-03','rhapsody-p2':'round5/rhapsody-test/page-02','rhapsody-p5':'round5/rhapsody-test/page-05','liebestraum-p2':'round6/regression-p2-run1/liebestraum3-p02','liebestraum-p5':'round6/regression-p5-run1/liebestraum3-p05','schubert':'round10/schubert-independent-test/page-01'}
        cache=ROOT/mapping[name]if name in mapping else None
    excluded=[]
    if cache is not None and(cache/'source-events.json').exists():excluded=json.loads((cache/'source-events.json').read_text())['targets']
    if name in ['liebestraum-p2','liebestraum-p5','rhapsody-p2','rhapsody-p5']:excluded=json.loads((ROOT/'round10/checks-final'/name/'source-events.json').read_text())['targets']
    cases.append((name,case,cache,p.parent/'candidate.musicxml',excluded))
cases.append(('moonlight',ROOT/'round11/moonlight-independent-test/baseline/page-01',ROOT/'round11/moonlight-independent-test/page-01',ROOT/'round12/runner-moonlight/page-01/source.candidate.musicxml',[]))
for name,case,cache,previous,excluded in cases:
    start=time.perf_counter();folder=out/name;folder.mkdir(exist_ok=True)
    seg=json.loads(((cache/'augmented-segmentation.json')if cache is not None else case/'segmentation.json').read_text())
    p=plan(case/'source.png',case/'source.musicxml',case/'tokens.json',seg,excluded);(folder/'plan.json').write_text(json.dumps(p,indent=2))
    a=apply(p,previous,folder/'candidate.musicxml');valid.assertValid(__import__('lxml').etree.parse(str(folder/'candidate.musicxml')))
    row={'case':name,'applied_changes':a['applied_changes'],'changes':p['changes'],'span_count':len(p['spans']),
      'candidate_byte_identical':previous.read_bytes()==(folder/'candidate.musicxml').read_bytes(),'xsd_valid':True,'source_accuracy_of_new_changes_certified':False,'seconds':round(time.perf_counter()-start,2)}
    rows.append(row);(out/'results.json').write_text(json.dumps(rows,indent=2));print(json.dumps({k:v for k,v in row.items()if k!='changes'}),flush=True)
assert all(hashlib.sha256(Path(x['path']).read_bytes()).hexdigest()==x['sha256']for x in frozen)
