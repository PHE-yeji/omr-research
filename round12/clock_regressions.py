"""Check new source-clock pass against29 prior cached pages and source edits."""
import hashlib,json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'round9')]
from source_clock import plan,apply
from run_checks import schema
out=ROOT/'round12/regression';out.mkdir(exist_ok=True);files=sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py'))+[ROOT/'run_free_cadenza.py']
frozen=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in files];(out/'frozen.json').write_text(json.dumps(frozen,indent=2));valid=schema()
cases=[]
for name,c,cache in [
 ('arabesque',ROOT/'round9/arabesque-independent-test/baseline/page-01',ROOT/'round9/arabesque-independent-test/page-01'),
 ('op27',ROOT/'round8/op27-independent-test/baseline/page-06',ROOT/'round8/op27-independent-test/page-06'),
 ('nocturne',ROOT/'round7/nocturne-independent-test/baseline/page-03',ROOT/'round7/nocturne-independent-test/page-03'),
 ('rhapsody-p2',ROOT/'round5/rhapsody-test/baseline/page-02',ROOT/'round5/rhapsody-test/page-02'),
 ('rhapsody-p5',ROOT/'round5/rhapsody-test/baseline/page-05',ROOT/'round5/rhapsody-test/page-05'),
 ('liebestraum-p2',ROOT.parent/'reuse-validation/runs/liebestraum3-p02',ROOT/'round6/regression-p2-run1/liebestraum3-p02'),
 ('liebestraum-p5',ROOT.parent/'reuse-validation/runs/liebestraum3-p05',ROOT/'round6/regression-p5-run1/liebestraum3-p05')]:
    g=json.loads((ROOT/'round10/checks-final'/name/'source-events.json').read_text());cases.append((name,c,cache,ROOT/'round11/regression'/name/'candidate.musicxml',g['targets']))
for r in json.loads((ROOT/'round11/op53-resumed-pages.json').read_text()):
    name=f'op53-page-{r["page"]:02}';candidate=Path(r['candidate']);g=json.loads((candidate.parent/'source-events.json').read_text())
    cases.append((name,ROOT/'round11/op53-full-entrypoint/baseline'/f'page-{r["page"]:02}',candidate.parent,candidate,g['targets']))
cases.append(('schubert',ROOT/'round10/schubert-independent-test/baseline/page-01',ROOT/'round10/schubert-independent-test/page-01',ROOT/'round11/runner-schubert/page-01/source.candidate.musicxml',[]))
for c in [ROOT/'heldout'/f'debussy-clair-de-lune-p{i:02}'for i in[1,3,5,6]]+[ROOT/'heldout-round3/schumann'/f'page-{i:02}'for i in[3,6,9,12]]:
    name=c.name if c.parent.name!='schumann'else'schumann-'+c.name
    cases.append((name,c,None,ROOT/'round11/ordinary'/name/'candidate.musicxml',[]))
rows=[]
for name,c,cache,previous,exclude in cases:
    start=time.perf_counter();folder=out/name;folder.mkdir(exist_ok=True)
    if cache is not None:
        seg=json.loads((cache/'augmented-segmentation.json').read_text());beams=json.loads((cache/'beam-graph.json').read_text())
    else:
        seg=json.loads((c/'segmentation.json').read_text());beams=json.loads((ROOT/'round8/ordinary-final'/(name+'.beams.json')).read_text())
    p=plan(c/'source.png',c/'source.musicxml',c/'tokens.json',seg,beams,exclude);(folder/'plan.json').write_text(json.dumps(p,indent=2))
    candidate=folder/'candidate.musicxml';a=apply(p,previous,candidate);valid.assertValid(__import__('lxml').etree.parse(str(candidate)))
    row={'case':name,'proposal_count':len(p['proposals']),'timing_or_voice_changes':a['timing_or_voice_changes'],
      'candidate_byte_identical':candidate.read_bytes()==previous.read_bytes(),'xsd_valid':True,'whole_page_accuracy_claimed':False,'seconds':round(time.perf_counter()-start,2)}
    rows.append(row);(out/'results.json').write_text(json.dumps(rows,indent=2));print(json.dumps(row),flush=True)
assert all(hashlib.sha256(Path(x['path']).read_bytes()).hexdigest()==x['sha256']for x in frozen)
