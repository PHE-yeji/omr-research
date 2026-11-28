import argparse,hashlib,json,sys,time,traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round30'))
from numbered_clock import plan,apply
ap=argparse.ArgumentParser();ap.add_argument('--shard',type=int,default=0);args=ap.parse_args();OUT=ROOT/f'round30/regression-{args.shard}';OUT.mkdir(exist_ok=True);load=lambda p:json.loads(p.read_text());records=load(ROOT/'round18/prior-regression-final/results.json');rows=[]
frozen=hashlib.sha256((ROOT/'round30/numbered_clock.py').read_bytes()).hexdigest()
for r in records[args.shard::2]:
    folder=OUT/r['case'];folder.mkdir(exist_ok=True);start=time.time()
    try:
        case=Path(r['source_baseline']);previous=Path(r['input_beams']).parent;seg=load(previous/'augmented-segmentation.json');beam=load(Path(r['input_beams']));spans=load(previous/'source-events.json')['octave_spans'];candidate=ROOT/'round29/current-replay'/r['case']/'candidate.musicxml';p=plan(case/'source.png',case/'source.musicxml',case/'tokens.json',seg,beam,spans);(folder/'plan.json').write_text(json.dumps(p,indent=2));a=apply(p,candidate,folder/'candidate.musicxml');(folder/'audit.json').write_text(json.dumps(a,indent=2));row={'case':r['case'],'proposals':len(p['proposals']),'changes':a['changes'],'withheld':a['withheld'],'byte_identical':candidate.read_bytes()==(folder/'candidate.musicxml').read_bytes()}
    except Exception as e:row={'case':r['case'],'error':repr(e)};(folder/'error.txt').write_text(traceback.format_exc())
    assert hashlib.sha256((ROOT/'round30/numbered_clock.py').read_bytes()).hexdigest()==frozen
    row['seconds']=round(time.time()-start,2);rows.append(row);print(json.dumps(row),flush=True);(OUT/'results.json').write_text(json.dumps({'completed':len(rows),'total':len(records[args.shard::2]),'prototype_sha256':frozen,'rows':rows},indent=2))
