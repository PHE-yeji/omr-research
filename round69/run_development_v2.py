"""Independent source ledger repair; evaluation references are never opened."""
import argparse,hashlib,json,sys,time
from pathlib import Path
R=Path(__file__).resolve().parents[1];O=R/'round69';sys.path[:0]=[str(O),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts'),str(R/'round9')]
from source_ordinary_ledger_pitch import plan,apply
from run_checks import schema
from lxml import etree
ap=argparse.ArgumentParser();ap.add_argument('--manifest',type=Path,default=R/'round68/op48-recovered-complete-v1/manifest.json');ap.add_argument('--pages',type=int,nargs='+');ap.add_argument('--out',type=Path,required=True);ap.add_argument('--plan-only',action='store_true');a=ap.parse_args();a.out.mkdir(exist_ok=False);load=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();m=load(a.manifest);f=load(R/'round68/assembly-stack-frozen-v1.json');assert all(sha(q['path'])==q['sha256']for q in f);proto=[{'path':str(p),'sha256':sha(p)}for p in [O/'source_complete_ledger_columns.py',O/'source_ordinary_ledger_pitch.py',Path(__file__).resolve()]];(a.out/'prototype-frozen.json').write_text(json.dumps(proto,indent=2));rows=[]
for row in m['pages']:
 if a.pages and row['page']not in a.pages:continue
 case=Path(row['case']);stage=Path(row['candidate_before_complete_lane']).parent;candidate=Path(row['candidate_before_document_context']);t=time.time();p=plan(case/'source.png',case/'source.musicxml',case/'tokens.json',stage/'augmented-segmentation.json',stage/'beam-graph.json',candidate);out=a.out/f'page-{row["page"]:02}';out.mkdir();(out/'plan.json').write_text(json.dumps(p,indent=2));record={'page':row['page'],'proposals':[{'measure':q['measure'],'changes':[{'ordinal':c['ordinal'],'before':[c['before'][k]for k in ['step','alter','octave']],'after':c['after_pitch']}for c in q['changes']]}for q in p['proposals']],'review':p['review'],'seconds':round(time.time()-t,3),'original_candidate':str(candidate)}
 if not a.plan_only:
  target=out/'candidate.musicxml';audit=apply(p,candidate,target);schema().assertValid(etree.parse(str(target)));(out/'audit.json').write_text(json.dumps(audit,indent=2));record.update(candidate=str(target.resolve()),candidate_sha256=sha(target),changes=audit['changes'])
 rows.append(record);(a.out/'progress.json').write_text(json.dumps(rows,indent=2));print(record,flush=True)
assert all(sha(q['path'])==q['sha256']for q in f+proto);(a.out/'results.json').write_text(json.dumps({'pages':rows,'frozen_inputs_unchanged':True,'reference_used_for_inference':False,'general_goal_complete':False},indent=2))
