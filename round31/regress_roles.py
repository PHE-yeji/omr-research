import argparse,hashlib,json,sys,time,traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round31'))
from physical_roles import plan
from export_roles import apply
load=lambda p:json.loads(p.read_text());ap=argparse.ArgumentParser();ap.add_argument('--shard',type=int,required=True);args=ap.parse_args();OUT=ROOT/f'round31/regression-{args.shard}';OUT.mkdir(exist_ok=True);records=load(ROOT/'round18/prior-regression-final/results.json')[args.shard::2];frozen=load(ROOT/'round31/prototype-frozen.json');rows=[]
for r in records:
    start=time.time();folder=OUT/r['case'];folder.mkdir(exist_ok=True)
    try:
        case=Path(r['source_baseline']);previous=Path(r['input_beams']).parent;geometry=previous if(previous/'augmented-segmentation.json').exists()else ROOT/'round14/full-regression'/r['case'];prov=load(geometry/'source-events.json');assert hashlib.sha256(Path(prov['source']).read_bytes()).digest()==hashlib.sha256((case/'source.png').read_bytes()).digest();seg=load(geometry/'augmented-segmentation.json');beams=load(Path(r['input_beams']));spans=load(previous/'source-events.json')['octave_spans'];before=ROOT/'round29/current-replay'/r['case']/'candidate.musicxml';p=plan(case/'source.png',case/'source.musicxml',case/'tokens.json',seg,beams,spans,ROOT/'accidental-cnn/experiment3/model.pt');p['source_candidate_sha256']=hashlib.sha256(before.read_bytes()).hexdigest();(folder/'plan.json').write_text(json.dumps(p,indent=2));a=apply(p,before,case/'source.png',case/'tokens.json',folder/'candidate.musicxml');(folder/'audit.json').write_text(json.dumps(a,indent=2));row={'case':r['case'],'proposals':[q['measure']for q in p['proposals']],'changed_measures':[q['measure']for q in a['changes']],'already_correct':a.get('already_correct_measures',[]),'withheld':a['withheld'],'byte_identical':before.read_bytes()==(folder/'candidate.musicxml').read_bytes()}
    except Exception as e:row={'case':r['case'],'error':repr(e)};(folder/'error.txt').write_text(traceback.format_exc())
    for f in frozen:assert hashlib.sha256(Path(f['path']).read_bytes()).hexdigest()==f['sha256'],f['path']
    row['seconds']=round(time.time()-start,2);rows.append(row);(OUT/'results.json').write_text(json.dumps({'completed':len(rows),'total':len(records),'rows':rows,'experimental':True},indent=2));print(json.dumps(row),flush=True)
