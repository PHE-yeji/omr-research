"""Run the provisional cadenza gate on real ordinary-music control pages.

This checks false candidate selection; it does not claim baseline accuracy.
"""
import hashlib,json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from beam_graph import detect
from source_cadenza import build
out=ROOT/'round4/ordinary-page-controls';out.mkdir(parents=True,exist_ok=True)
paths=sorted((ROOT/'scripts').glob('*.py'))+[ROOT/'rhythm'/n for n in ['beam_graph.py','source_cadenza.py','flat_symbols.py']]
frozen=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in paths]
(out/'code-frozen.json').write_text(json.dumps(frozen,indent=2))
cases=[ROOT/'heldout'/f'debussy-clair-de-lune-p{page:02d}'for page in [1,3,5,6]]
cases+=[ROOT/'heldout-round3/schumann'/f'page-{page:02d}'for page in [3,6,9,12]]
rows=[]
for c in cases:
    start=time.perf_counter();name=c.name if c.parent.name!='schumann'else'schumann-'+c.name
    seg=json.loads((c/'segmentation.json').read_text());beams=detect(c/'source.png',seg)
    graph=build(c/'source.png',c/'source.musicxml',c/'tokens.json',seg,beams)
    (out/(name+'.source-events.json')).write_text(json.dumps(graph,indent=2))
    row={'case':name,'source':str(c),'selected_candidate_measures':graph['targets'],
         'expected_cadenza_selection':False,'passed_no_candidate_selection':not graph['targets'],
         'source_heads':sum(len(a['heads'])for a in graph['attacks']),
         'automatic_publication_approved':False,'seconds':round(time.perf_counter()-start,2)}
    rows.append(row);(out/'results.json').write_text(json.dumps(rows,indent=2));print(json.dumps(row),flush=True)
    assert all(hashlib.sha256(Path(e['path']).read_bytes()).hexdigest()==e['sha256']for e in frozen)
