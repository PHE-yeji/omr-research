import argparse,hashlib,json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_rest_clock import plan
ap=argparse.ArgumentParser();ap.add_argument('--shard',type=int,required=True);a=ap.parse_args();OUT=ROOT/f'round45/prior-regression-{a.shard}';OUT.mkdir(exist_ok=False);rows=[];records=json.loads((ROOT/'round18/prior-regression-final/results.json').read_text())[a.shard::2]
for record in records:
    start=time.time();case=Path(record['source_baseline']);beam=Path(record['input_beams']);candidate=Path(record['candidate']);assert hashlib.sha256(candidate.read_bytes()).hexdigest()==record['candidate_sha256'];sf=beam.parent/'augmented-segmentation.json';sf=sf if sf.exists()else case/'segmentation.json';seg=json.loads(sf.read_text());u=json.loads(beam.read_text())['unit'];r=plan(case/'source.png',case/'source.musicxml',case/'tokens.json',seg,u,candidate);row={'case':record['case'],'proposals':[p['measure']for p in r['proposals']],'reviews':len(r['review']),'seconds':round(time.time()-start,2),'segmentation':str(sf),'existing_candidate_verified':True};rows.append(row);(OUT/(record['case']+'.json')).write_text(json.dumps(r,indent=2));(OUT/'results.json').write_text(json.dumps({'completed':len(rows),'total':len(records),'rows':rows},indent=2));print(json.dumps(row),flush=True)
