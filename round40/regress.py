import argparse,json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round40'),str(ROOT/'rhythm')]
from source_mixed_clock import plan
ap=argparse.ArgumentParser();ap.add_argument('--shard',type=int,required=True);a=ap.parse_args();OUT=ROOT/f'round40/regression-{a.shard}';OUT.mkdir(exist_ok=True);rows=[];records=json.loads((ROOT/'round18/prior-regression-final/results.json').read_text())[a.shard::2]
for record in records:
    start=time.time();case=Path(record['source_baseline']);seg=json.loads((case/'segmentation.json').read_text());u=json.loads(Path(record['input_beams']).read_text())['unit'];r=plan(case/'source.png',case/'source.musicxml',case/'tokens.json',seg,u);row={'case':record['case'],'proposals':[p['measure']for p in r['proposals']],'reviews':r['review'],'seconds':round(time.time()-start,2)};rows.append(row);(OUT/(record['case']+'.json')).write_text(json.dumps(r,indent=2));(OUT/'results.json').write_text(json.dumps({'completed':len(rows),'total':len(records),'rows':rows},indent=2));print(json.dumps({k:v for k,v in row.items()if k!='reviews'}),flush=True)
