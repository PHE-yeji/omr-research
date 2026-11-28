"""Discover changed source segmentation on consumed scores, not blind tests."""
import argparse,hashlib,json,sys,time
from pathlib import Path
import cv2
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'round68'),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_filled_chord_clusters import augment
load=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
ap=argparse.ArgumentParser();ap.add_argument('--shard',type=int,required=True);a=ap.parse_args();out=R/f'round68/prior-source-scan-{a.shard}-v1';out.mkdir(exist_ok=False);rows=[]
paths=[p for p in sorted((R/f'round61/prior-regression-{a.shard}-v1').glob('*.json'))if p.name not in ['progress.json','results.json']]
for path in paths:
 old=load(path);inputs={k:Path(v)for k,v in old['inference_inputs'].items()};g=cv2.imread(str(inputs['image']),0);seg=load(inputs['segmentation']);u=load(inputs['beam_graph'])['unit'];before=json.dumps(seg,sort_keys=True);t=time.time();aug=augment(g,seg,u);audit=aug['filled_chord_cluster_recovery'];(out/(path.stem+'.json')).write_text(json.dumps(audit,indent=2));row={'case':path.stem,'accepted_clusters':len(audit['accepted']),'recovered_bodies':sum(len(q['proof']['bodies'])for q in audit['accepted']),'consumed_proposals':sum(len(q['consumed_proposal_ids'])for q in audit['accepted']),'rejected':len(audit['rejected']),'seconds':round(time.time()-t,3),'source_unchanged':json.dumps(seg,sort_keys=True)==before and sha(old['candidate'])==old['candidate_sha256'],'inference_inputs':old['inference_inputs']};rows.append(row);assert row['source_unchanged'];(out/'progress.json').write_text(json.dumps({'completed':len(rows),'total':len(paths),'rows':rows},indent=2));print({k:v for k,v in row.items()if k!='inference_inputs'},flush=True)
(out/'results.json').write_text(json.dumps({'completed':len(rows),'total':len(paths),'rows':rows,'complete_pipeline_regression':False,'reference_used':False},indent=2))
