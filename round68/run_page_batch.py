import concurrent.futures,json,subprocess,sys
from pathlib import Path
R=Path(__file__).resolve().parents[1];O=R/'round68';state=O/'op48-page-batch-v1.json';assert not state.exists();rows=[]
def run(page):
 out=O/f'op48-guarded-page-{page:02}-v1';cmd=[sys.executable,str(O/'run_guarded_page.py'),'--pdf',str(R/'round67/unseen-op48no1/chopin-nocturne-op48-1-noctave.pdf'),'--cached-baseline',str(R/'round67/unseen-op48no1/first-inference/baseline'),'--cached-stages',str(R/'round67/unseen-op48no1/first-inference'),'--cached-masks',str(R/'round67/unseen-op48no1/first-inference'),'--page',str(page),'--out',str(out)]
 with (O/f'op48-guarded-page-{page:02}-v1.log').open('w',encoding='utf8')as f:p=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT)
 return {'page':page,'out':str(out),'exit_code':p.returncode,'command':cmd}
with concurrent.futures.ThreadPoolExecutor(max_workers=3)as pool:
 futures=[pool.submit(run,p)for p in [2,3,4,5,6]]
 for f in concurrent.futures.as_completed(futures):
  rows.append(f.result());state.write_text(json.dumps({'completed':len(rows),'total':5,'rows':sorted(rows,key=lambda r:r['page'])},indent=2));print(rows[-1],flush=True)
assert all(q['exit_code']==0 for q in rows)
