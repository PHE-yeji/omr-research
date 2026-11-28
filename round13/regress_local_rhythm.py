"""Re-run the new source pass on32 prior real pages, preserving failures."""
import collections,hashlib,json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'round9')]
from partial_source_rhythm import plan,apply
from voice_serialization import canonicalize
from xml_events import analyze
from run_checks import schema
from lxml import etree
out=ROOT/'round13/regression';out.mkdir(exist_ok=True);valid=schema();rows=[]
mapping={'arabesque':'round9/arabesque-independent-test/page-01','op27':'round8/op27-independent-test/page-06','nocturne':'round7/nocturne-independent-test/page-03',
 'rhapsody-p2':'round5/rhapsody-test/page-02','rhapsody-p5':'round5/rhapsody-test/page-05',
 'liebestraum-p2':'round6/regression-p2-run1/liebestraum3-p02','liebestraum-p5':'round6/regression-p5-run1/liebestraum3-p05','schubert':'round10/schubert-independent-test/page-01',
 'moonlight':'round11/moonlight-independent-test/page-01','pathetique-frozen':'round12/pathetique-independent-test/page-01'}
op53={int(r['page']):Path(r['candidate'])for r in json.loads((ROOT/'round11/op53-resumed-pages.json').read_text())}
frozen=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in sorted((ROOT/'rhythm').glob('*.py'))+[ROOT/'run_free_cadenza.py']]
(out/'frozen.json').write_text(json.dumps(frozen,indent=2))
for r in json.loads((ROOT/'round12/canonical-regression/results.json').read_text()):
    name=r['case'];folder=out/name
    if(folder/'result.json').exists():rows.append(json.loads((folder/'result.json').read_text()));continue
    folder.mkdir(exist_ok=True);start=time.perf_counter()
    previous=ROOT/'round12/canonical-regression'/name/'candidate.musicxml'
    if name=='moonlight':case=ROOT/'round11/moonlight-independent-test/baseline/page-01'
    elif name=='pathetique-frozen':case=ROOT/'round12/pathetique-independent-test/baseline/page-01'
    else:case=Path(json.loads((ROOT/'round12/regression'/name/'plan.json').read_text())['primary']).parent
    if name.startswith('op53-'):cache=op53[int(name[-2:])].parent
    else:cache=ROOT/mapping[name]if name in mapping else None
    ss=json.loads(((cache/'augmented-segmentation.json')if cache else case/'segmentation.json').read_text())
    bb=json.loads(((cache/'beam-graph.json')if cache else ROOT/'round8/ordinary-final'/(name+'.beams.json')).read_text())
    excluded=set()
    if cache and(cache/'source-events.json').exists():excluded.update(json.loads((cache/'source-events.json').read_text())['targets'])
    if name in ['liebestraum-p2','liebestraum-p5','rhapsody-p2','rhapsody-p5']:
        excluded.update(json.loads((ROOT/'round10/checks-final'/name/'source-events.json').read_text())['targets'])
    # Existing source repairs own their measures. Avoid replaying those again
    # against their unmodified model clock/pitch context.
    for stage in ['regression','short-regression']:
        pp=ROOT/'round12'/stage/name/'plan.json'
        if pp.exists():
            old=json.loads(pp.read_text())
            excluded.update(p['measure']for p in old.get('proposals',[]))
            excluded.update(p['measure']for p in old.get('changes',[]))
    if name=='moonlight':excluded.add(12)
    p=plan(case/'source.png',case/'source.musicxml',case/'tokens.json',ss,bb,excluded)
    (folder/'plan.json').write_text(json.dumps(p,indent=2))
    a=apply(p,previous,folder/'candidate.musicxml');canonicalize(folder/'candidate.musicxml',folder/'candidate.musicxml')
    valid.assertValid(etree.parse(str(folder/'candidate.musicxml')))
    _,before=analyze(previous);_,after=analyze(folder/'candidate.musicxml')
    counter=lambda ee:collections.Counter(json.dumps(e,sort_keys=True)for e in ee)
    row={'case':name,'candidate':str(folder/'candidate.musicxml'),'proposals':[{'kind':p['kind'],'measure':p['measure'],'edits':p['edits']}for p in p['proposals']],
        'exact_previous_event_multiset_preserved':counter(before)==counter(after),'xsd_valid':True,
        'candidate_sha256':hashlib.sha256((folder/'candidate.musicxml').read_bytes()).hexdigest(),
        'whole_page_accuracy_claimed':False,'seconds':round(time.perf_counter()-start,2)}
    (folder/'result.json').write_text(json.dumps(row,indent=2));rows.append(row)
    (out/'results.json').write_text(json.dumps(rows,indent=2));print(json.dumps(row),flush=True)
assert all(hashlib.sha256(Path(f['path']).read_bytes()).hexdigest()==f['sha256']for f in frozen)
(out/'results.json').write_text(json.dumps(rows,indent=2))
