"""Source-only whole-page grace repair using immutable cached predictions."""
import argparse,hashlib,json,sys,time
from pathlib import Path
R=Path(__file__).resolve().parents[1];O=R/'round70';sys.path[:0]=[str(O),str(R/'round69'),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts'),str(R/'round9')]
from source_missing_grace_numbered import plan,apply
from run_checks import schema
from lxml import etree
ap=argparse.ArgumentParser();ap.add_argument('--manifest',type=Path,default=R/'round68/op48-recovered-complete-v1/manifest.json');ap.add_argument('--ledger-runs',type=Path,nargs='*');ap.add_argument('--pages',type=int,nargs='+');ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(exist_ok=False);load=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();m=load(a.manifest);freeze=load(R/'round69/stack-frozen-v1.json');assert all(sha(q['path'])==q['sha256']for q in freeze);proto=[{'path':str(p),'sha256':sha(p)}for p in [O/'source_small_beam_group.py',O/'source_complete_header_key.py',O/'source_grace_accidental_lane.py',O/'source_missing_grace.py',O/'source_missing_grace_numbered.py',Path(__file__).resolve()]];(a.out/'prototype-frozen.json').write_text(json.dumps(proto,indent=2));ledger={}
for folder in a.ledger_runs or []:
 for q in load(folder/'results.json')['pages']:
  assert sha(q['candidate'])==q['candidate_sha256'];ledger[q['page']]=q['candidate']
rows=[]
for row in m['pages']:
 if a.pages and row['page']not in a.pages:continue
 case=Path(row['case']);stage=Path(row['candidate_before_complete_lane']).parent;candidate=Path(ledger.get(row['page'],row['candidate_before_document_context']));before=sha(candidate);t=time.time();p=plan(case/'source.png',case/'source.musicxml',case/'tokens.json',stage/'augmented-segmentation.json',stage/'beam-graph.json',candidate);out=a.out/f'page-{row["page"]:02}';out.mkdir();(out/'plan.json').write_text(json.dumps(p,indent=2));target=out/'candidate.musicxml';audit=apply(p,candidate,target);schema().assertValid(etree.parse(str(target)));assert sha(candidate)==before;(out/'audit.json').write_text(json.dumps(audit,indent=2));record={'page':row['page'],'original_candidate':str(candidate),'candidate':str(target.resolve()),'candidate_sha256':sha(target),'changes':audit['changes'],'review':p['review'],'seconds':round(time.time()-t,3)};rows.append(record);(a.out/'progress.json').write_text(json.dumps(rows,indent=2));print(record,flush=True)
assert all(sha(q['path'])==q['sha256']for q in freeze+proto);(a.out/'results.json').write_text(json.dumps({'pages':rows,'frozen_inputs_unchanged':True,'reference_used_for_inference':False,'general_goal_complete':False},indent=2))
