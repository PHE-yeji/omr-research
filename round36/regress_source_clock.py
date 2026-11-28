import argparse,json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round36'));from source_alternating_clock import plan
ap=argparse.ArgumentParser();ap.add_argument('--shard',type=int,required=True);a=ap.parse_args();OUT=ROOT/f'round36/regression-{a.shard}';OUT.mkdir(exist_ok=True);records=json.loads((ROOT/'round18/prior-regression-final/results.json').read_text())[a.shard::2];rows=[]
for r in records:
    start=time.time();case=Path(r['source_baseline']);seg=json.loads((case/'segmentation.json').read_text());beams=json.loads(Path(r['input_beams']).read_text());result=plan(case/'source.png',case/'source.musicxml',case/'tokens.json',seg,beams['unit']);row={'case':r['case'],'proposals':len(result['proposals']),'measures':[p['measure']for p in result['proposals']],'reviews':len(result['review']),'seconds':round(time.time()-start,2)};rows.append(row);(OUT/(r['case']+'.json')).write_text(json.dumps(result,indent=2));(OUT/'results.json').write_text(json.dumps({'completed':len(rows),'total':len(records),'rows':rows},indent=2));print(json.dumps(row),flush=True)
