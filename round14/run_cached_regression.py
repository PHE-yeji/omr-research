"""Run current complete reconstruction/postpasses on actual cached baselines.

No model rerun; no reference data loaded. Saved raw beam hypotheses are
revalidated against original pixels, preserving raw failures and new plans.
"""
import argparse,collections,hashlib,json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT/'round9')]
from source_cadenza import build,export_candidate
from beam_endpoints import recover_long_stems
from beam_groups import consolidate
from source_accidentals import plan as accidentals,apply as apply_accidentals
from source_clock import plan as clock,apply as apply_clock
from short_octave_source import plan as short,apply as apply_short
from partial_source_rhythm import plan as local,apply as apply_local
from voice_serialization import canonicalize
from run_checks import schema
from lxml import etree
from xml_events import analyze
ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);ap.add_argument('--only',nargs='*');args=ap.parse_args()
args.out.mkdir(exist_ok=True,parents=True);valid=schema();model=ROOT/'accidental-cnn/experiment3/model.pt'
mapping={'arabesque':'round9/arabesque-independent-test/page-01','op27':'round8/op27-independent-test/page-06','nocturne':'round7/nocturne-independent-test/page-03',
 'rhapsody-p2':'round5/rhapsody-test/page-02','rhapsody-p5':'round5/rhapsody-test/page-05',
 'liebestraum-p2':'round6/regression-p2-run1/liebestraum3-p02','liebestraum-p5':'round6/regression-p5-run1/liebestraum3-p05','schubert':'round10/schubert-independent-test/page-01',
 'moonlight':'round11/moonlight-independent-test/page-01','pathetique-frozen':'round12/pathetique-independent-test/page-01',
 'mozart-frozen':'round13/mozart-independent-test/page-01'}
op53={r['page']:Path(r['candidate']).parent for r in json.loads((ROOT/'round11/op53-resumed-pages.json').read_text())}
names=[r['case']for r in json.loads((ROOT/'round13/regression/results.json').read_text())]+['mozart-frozen'];rows=[]
frozen=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py'))+[ROOT/'run_free_cadenza.py']]
(args.out/'frozen.json').write_text(json.dumps(frozen,indent=2))
for name in names:
    if args.only and name not in args.only:continue
    folder=args.out/name
    if(folder/'result.json').exists():rows.append(json.loads((folder/'result.json').read_text()));continue
    folder.mkdir(exist_ok=True);start=time.perf_counter()
    if name=='moonlight':case=ROOT/'round11/moonlight-independent-test/baseline/page-01'
    elif name=='pathetique-frozen':case=ROOT/'round12/pathetique-independent-test/baseline/page-01'
    elif name=='mozart-frozen':case=ROOT/'round13/mozart-independent-test/baseline/page-01'
    else:case=Path(json.loads((ROOT/'round12/regression'/name/'plan.json').read_text())['primary']).parent
    if name.startswith('op53-'):cache=op53[int(name[-2:])]
    else:cache=ROOT/mapping[name]if name in mapping else None
    ss=json.loads(((cache/'augmented-segmentation.json')if cache else case/'segmentation.json').read_text())
    rawpath=cache/'raw-beam-graph.json'if cache else ROOT/'round8/ordinary-final'/(name+'.raw-beams.json')
    if rawpath.exists():
        raw=json.loads(rawpath.read_text());raw=recover_long_stems(case/'source.png',raw,ss);bb=consolidate(case/'source.png',raw)
        (folder/'endpoint-refined-raw-beam-graph.json').write_text(json.dumps(raw,indent=2))
    else:
        # Older ordinary controls retained only the consolidated graph. Use
        # the actual detector rather than pretending it is an equivalent raw.
        from beam_graph import detect
        raw=recover_long_stems(case/'source.png',detect(case/'source.png',ss),ss);bb=consolidate(case/'source.png',raw)
        (folder/'endpoint-refined-raw-beam-graph.json').write_text(json.dumps(raw,indent=2))
    (folder/'beam-graph.json').write_text(json.dumps(bb,indent=2));(folder/'augmented-segmentation.json').write_text(json.dumps(ss,indent=2))
    g=build(case/'source.png',case/'source.musicxml',case/'tokens.json',ss,bb,model,True)
    (folder/'source-events.json').write_text(json.dumps(g,indent=2));candidate=folder/'candidate.musicxml';export_candidate(g,candidate)
    p=accidentals(case/'source.png',case/'source.musicxml',case/'tokens.json',ss,model,g['targets']);apply_accidentals(p,candidate,candidate)
    p=clock(case/'source.png',case/'source.musicxml',case/'tokens.json',ss,bb,g['targets']);a=apply_clock(p,candidate,candidate)
    clocked={e['measure']for e in a['changed_measures']};(folder/'source-clock-plan.json').write_text(json.dumps(p,indent=2))
    p=short(case/'source.png',case/'source.musicxml',case/'tokens.json',ss,g['targets']);a=apply_short(p,candidate,candidate)
    shortened={e['measure']for e in a['changes']};(folder/'short-octave-plan.json').write_text(json.dumps(p,indent=2))
    p=local(case/'source.png',case/'source.musicxml',case/'tokens.json',ss,bb,set(g['targets'])|clocked|shortened);apply_local(p,candidate,candidate)
    (folder/'local-rhythm-plan.json').write_text(json.dumps(p,indent=2));canonicalize(candidate,candidate);valid.assertValid(etree.parse(str(candidate)))
    previous=ROOT/'round13/regression'/name/'candidate.musicxml'
    if name=='mozart-frozen':previous=ROOT/'round13/mozart-independent-test/page-01/source.candidate.musicxml'
    _,before=analyze(previous);_,after=analyze(candidate);counter=lambda ee:collections.Counter(json.dumps(e,sort_keys=True)for e in ee)
    changes=sorted(mi for mi in{e['measure_index']for e in before+after}if counter([e for e in before if e['measure_index']==mi])!=counter([e for e in after if e['measure_index']==mi]))
    row={'case':name,'baseline':str(case),'candidate':str(candidate),'candidate_sha256':hashlib.sha256(candidate.read_bytes()).hexdigest(),
        'targets':g['targets'],'musically_changed_measures_from_round13':changes,'exact_previous_events_preserved':not changes,
        'pitched_notes_before':sum(not e['rest']for e in before),'pitched_notes_after':sum(not e['rest']for e in after),
        'xsd_valid':True,'whole_page_accuracy_claimed':False,'seconds':round(time.perf_counter()-start,2)}
    (folder/'result.json').write_text(json.dumps(row,indent=2));rows.append(row);(args.out/'results.json').write_text(json.dumps(rows,indent=2));print(json.dumps(row),flush=True)
assert all(hashlib.sha256(Path(f['path']).read_bytes()).hexdigest()==f['sha256']for f in frozen)
(args.out/'results.json').write_text(json.dumps(rows,indent=2))
