"""New builder/digit OCR on eight cached ordinary source pages."""
import hashlib,json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_cadenza import build
out=ROOT/'round10/ordinary-final';out.mkdir(exist_ok=True)
files=sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py'))
frozen=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in files]
(out/'frozen.json').write_text(json.dumps(frozen,indent=2));rows=[]
cases=[ROOT/'heldout'/f'debussy-clair-de-lune-p{p:02}'for p in [1,3,5,6]]+[ROOT/'heldout-round3/schumann'/f'page-{p:02}'for p in [3,6,9,12]]
for c in cases:
    start=time.perf_counter();name=c.name if c.parent.name!='schumann'else'schumann-'+c.name
    s=json.loads((c/'segmentation.json').read_text());b=json.loads((ROOT/'round8/ordinary-final'/(name+'.beams.json')).read_text())
    g=build(c/'source.png',c/'source.musicxml',c/'tokens.json',s,b,ROOT/'accidental-cnn/experiment3/model.pt',True)
    (out/(name+'.source-events.json')).write_text(json.dumps(g,indent=2))
    row={'case':name,'selected':g['targets'],'passed':not g['targets'],'measured_enabled':True,'beam_cache_from':'round8 unchanged detector','whole_page_accuracy_claimed':False,'seconds':round(time.perf_counter()-start,2)}
    rows.append(row);(out/'results.json').write_text(json.dumps(rows,indent=2));print(json.dumps(row),flush=True)
assert all(r['passed']for r in rows)
assert all(hashlib.sha256(Path(x['path']).read_bytes()).hexdigest()==x['sha256']for x in frozen)
