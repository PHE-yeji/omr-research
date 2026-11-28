import argparse,json,sys,time,traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round29'))
from closed_octave_transfer import plan,apply
ap=argparse.ArgumentParser();ap.add_argument('--shard',type=int,default=0);ap.add_argument('--parts',type=int,default=1);args=ap.parse_args();OUT=ROOT/f'round29/regression-{args.shard}';OUT.mkdir(exist_ok=True);records=json.loads((ROOT/'round18/prior-regression-final/results.json').read_text())[args.shard::args.parts];rows=[]
for record in records:
    start=time.time();folder=OUT/record['case'];folder.mkdir(exist_ok=True)
    try:
        case=Path(record['source_baseline']);s=json.loads((case/'segmentation.json').read_text());p=plan(case/'source.png',case/'source.musicxml',case/'tokens.json',s);(folder/'plan.json').write_text(json.dumps(p,indent=2));a=apply(p,Path(record['candidate']),folder/'candidate.musicxml');(folder/'audit.json').write_text(json.dumps(a,indent=2));row={'case':record['case'],'transactions':len(p['transactions']),'disproved_fragments':len(p['disproved_beam_fragments']),'applied':len(a['changes']),'changes':a['changes'],'not_applied':a['not_applied'],'candidate':str(folder/'candidate.musicxml'),'byte_identical':Path(record['candidate']).read_bytes()==(folder/'candidate.musicxml').read_bytes()}
    except Exception as error:row={'case':record['case'],'error':repr(error)};(folder/'error.txt').write_text(traceback.format_exc())
    row['seconds']=round(time.time()-start,2);rows.append(row);print(json.dumps(row),flush=True);(OUT/'results.json').write_text(json.dumps({'completed':len(rows),'total':len(records),'rows':rows,'whole_score_accuracy_claimed':False},indent=2))
