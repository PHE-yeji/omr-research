"""Final all-page reconstruction with current code and verified current beams.

Uses completed real detector outputs; older incompatible raw caches are not
reused for Nocturne/Liebestraum/Rhapsody. No inference/reference access.
"""
import argparse,collections,hashlib,json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT/'round9')]
from source_cadenza import build,export_candidate
from source_accidentals import plan as accidentals,apply as apply_accidentals
from source_clock import plan as clock,apply as apply_clock
from short_octave_source import plan as short,apply as apply_short
from partial_source_rhythm import plan as local,apply as apply_local
from voice_serialization import canonicalize
from xml_events import analyze
from run_checks import schema
from lxml import etree
ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);args=ap.parse_args();args.out.mkdir(exist_ok=True,parents=True)
valid=schema();model=ROOT/'accidental-cnn/experiment3/model.pt';names=[x['case']for x in json.loads((ROOT/'round13/regression/results.json').read_text())]+['mozart-frozen'];rows=[]
frozen=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py'))+[ROOT/'run_free_cadenza.py']]
(args.out/'frozen.json').write_text(json.dumps(frozen,indent=2))
for name in names:
    folder=args.out/name
    if(folder/'result.json').exists():rows.append(json.loads((folder/'result.json').read_text()));continue
    folder.mkdir(exist_ok=True);start=time.perf_counter();base=ROOT/'round14/full-regression'/name
    record=base/'result.json'
    if record.exists():case=Path(json.loads(record.read_text())['baseline'])
    elif name=='rhapsody-p5':case=ROOT/'round5/rhapsody-test/baseline/page-05'
    else:raise ValueError('No completed source baseline '+name)
    ss=json.loads((base/'augmented-segmentation.json').read_text());beamfolder=base
    if name=='nocturne':beamfolder=ROOT/'round14/runner-nocturne/page-03'
    elif name=='liebestraum-p5':beamfolder=ROOT/'round14/fresh-liebestraum-p5'
    elif name=='rhapsody-p5':beamfolder=ROOT/'round14/fresh-rhapsody-p5-fixed'
    bb=json.loads((beamfolder/'beam-graph.json').read_text())
    (folder/'input-geometry.json').write_text(json.dumps({'case':str(case),'segmentation':str(base/'augmented-segmentation.json'),'current_detector_beams':str(beamfolder/'beam-graph.json')},indent=2))
    g=build(case/'source.png',case/'source.musicxml',case/'tokens.json',ss,bb,model,True)
    (folder/'source-events.json').write_text(json.dumps(g,indent=2));candidate=folder/'candidate.musicxml';export_candidate(g,candidate)
    p=accidentals(case/'source.png',case/'source.musicxml',case/'tokens.json',ss,model,g['targets']);apply_accidentals(p,candidate,candidate)
    p=clock(case/'source.png',case/'source.musicxml',case/'tokens.json',ss,bb,g['targets']);a=apply_clock(p,candidate,candidate);excluded=set(g['targets'])|{x['measure']for x in a['changed_measures']}
    p=short(case/'source.png',case/'source.musicxml',case/'tokens.json',ss,g['targets']);a=apply_short(p,candidate,candidate);excluded|={x['measure']for x in a['changes']}
    p=local(case/'source.png',case/'source.musicxml',case/'tokens.json',ss,bb,excluded);apply_local(p,candidate,candidate);canonicalize(candidate,candidate);valid.assertValid(etree.parse(str(candidate)))
    previous=ROOT/'round13/regression'/name/'candidate.musicxml'
    if name=='mozart-frozen':previous=ROOT/'round13/mozart-independent-test/page-01/source.candidate.musicxml'
    _,before=analyze(previous);_,after=analyze(candidate)
    count=lambda ee:collections.Counter(json.dumps({k:v for k,v in e.items()if k!='accidental'},sort_keys=True)for e in ee)
    changes=sorted(m for m in{e['measure_index']for e in before+after}if count([e for e in before if e['measure_index']==m])!=count([e for e in after if e['measure_index']==m]))
    row={'case':name,'candidate':str(candidate.resolve()),'source_baseline':str(case),'input_beams':str(beamfolder/'beam-graph.json'),
        'candidate_sha256':hashlib.sha256(candidate.read_bytes()).hexdigest(),'targets':g['targets'],
        'musically_changed_measures_from_round13':changes,'previous_musical_events_preserved':not changes,
        'pitched_notes_before':sum(not e['rest']for e in before),'pitched_notes_after':sum(not e['rest']for e in after),
        'xsd_valid':True,'whole_page_accuracy_claimed':False,'seconds':round(time.perf_counter()-start,2)}
    (folder/'result.json').write_text(json.dumps(row,indent=2));rows.append(row);(args.out/'results.json').write_text(json.dumps(rows,indent=2));print(json.dumps(row),flush=True)
assert all(hashlib.sha256(Path(x['path']).read_bytes()).hexdigest()==x['sha256']for x in frozen)
(args.out/'results.json').write_text(json.dumps(rows,indent=2))
