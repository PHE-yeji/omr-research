import argparse,json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];ap=argparse.ArgumentParser();ap.add_argument('--label',required=True);ap.add_argument('--case',type=Path,required=True);ap.add_argument('--folder',type=Path,required=True);ap.add_argument('--candidate',type=Path,required=True);ap.add_argument('--export',action='store_true');a=ap.parse_args();sys.path[:0]=[str(ROOT/'round50'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_complete_lane import plan
start=time.time();seg=json.loads((a.folder/'augmented-segmentation.json').read_text());u=json.loads((a.folder/'beam-graph.json').read_text())['unit'];r=plan(a.case/'source.png',a.case/'source.musicxml',a.case/'tokens.json',seg,u,a.candidate);(ROOT/f'round50/{a.label}-plan.json').write_text(json.dumps(r,indent=2));record={'seconds':time.time()-start,'proposals':[(p['measure'],p['voice'],len(p['rows']))for p in r['proposals']],'reviews':r['review']}
if a.export:
    from source_complete_lane_export import apply
    audit=apply(r,a.candidate,ROOT/f'round50/{a.label}-development-stage.musicxml');(ROOT/f'round50/{a.label}-export.json').write_text(json.dumps(audit,indent=2));record['export']=audit
print(json.dumps(record,indent=2))
