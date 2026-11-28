"""Observe actual owning cleanup inputs; no recognition policy changed."""
import json,runpy,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round49';sys.path[:0]=[str(ROOT.parent/'homr')]
import homr.staff_parsing as parsing
original=parsing.restore_unmarked_triplets;records=[]
def dump(symbols):return [{**{k:getattr(s,k)for k in ['rhythm','pitch','lift','articulation','slur','position']},'image_coordinates':s.image_coordinates}for s in symbols]
def trace(symbols):
    before=dump(symbols);result=original(symbols);after=dump(result);assert len(before)==len(after);changes=[{'token':i,'before':a,'after':b}for i,(a,b)in enumerate(zip(before,after))if a!=b];records.append({'before':before,'after':after,'changes':changes});(OUT/'actual-cleanup-trace.json').write_text(json.dumps(records,indent=2));return result
parsing.restore_unmarked_triplets=trace;sys.argv=[str(ROOT/'round48/run_prefix.py'),'--image',str(ROOT/'round47/first-inference/baseline/page-01/source.png'),'--out',str(OUT/'actual-page1-cleanup-trace')];runpy.run_path(str(ROOT/'round48/run_prefix.py'),run_name='__main__');print(json.dumps({'cleanup_calls':len(records),'changed_tokens':sum(len(r['changes'])for r in records),'production_not_modified':True}))
