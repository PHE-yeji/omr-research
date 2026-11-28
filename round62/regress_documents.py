import json,sys,time
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'round62'),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts')]
from source_document_volta_export import run
from source_document_ties import sha
O=R/'round62/document-regressions-v1';O.mkdir(exist_ok=False);rows=[]
for name,source in [('schumann',R/'round61/actual-complete-schumann'),('mendelssohn',R/'round61/cached-complete-mendelssohn')]:
 manifest=json.loads((source/'manifest.json').read_text());pages=[{k:q[k]for k in ['page','case','candidate','xml_boundary_measure_map']}for q in manifest['pages']];before=[sha(q['candidate'])for q in pages];t=time.time();p=run(pages,O/name);rows.append({'work':name,'pages':len(pages),'changes':p['audit']['changes'],'same_original_page_paths_and_hashes':p['pages']==pages and before==[sha(q['candidate'])for q in pages],'seconds':time.time()-t});print(rows[-1],flush=True);assert not p['audit']['changes']and rows[-1]['same_original_page_paths_and_hashes']
(O/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(rows),'rows':rows},indent=2))
