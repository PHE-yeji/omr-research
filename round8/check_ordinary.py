"""Recheck real ordinary pages after beam-head deduplication."""
import concurrent.futures,hashlib,json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from beam_graph import detect
from beam_groups import consolidate
from source_cadenza import build

def run(case):
    started=time.perf_counter();c=Path(case);s=json.loads((c/'segmentation.json').read_text())
    name=c.name if c.parent.name!='schumann'else'schumann-'+c.name
    raw=detect(c/'source.png',s);b=consolidate(c/'source.png',raw)
    g=build(c/'source.png',c/'source.musicxml',c/'tokens.json',s,b)
    out=ROOT/'round8/ordinary-final';(out/(name+'.beams.json')).write_text(json.dumps(b,indent=2))
    (out/(name+'.source-events.json')).write_text(json.dumps(g,indent=2))
    return {'case':name,'selected':g['targets'],'expected_no_free_cadenza':True,
            'passed':not g['targets'],'discarded_duplicate_head_hypotheses':len(g['discarded_duplicate_beam_head_hypotheses']),
            'whole_page_pitch_rhythm_accuracy_claimed':False,'seconds':round(time.perf_counter()-started,2)}

if __name__=='__main__':
    out=ROOT/'round8/ordinary-final';out.mkdir(exist_ok=True)
    paths=sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py'))+[Path(__file__)]
    frozen=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in paths]
    (out/'frozen.json').write_text(json.dumps(frozen,indent=2))
    cases=[ROOT/'heldout'/f'debussy-clair-de-lune-p{p:02}'for p in [1,3,5,6]]+[ROOT/'heldout-round3/schumann'/f'page-{p:02}'for p in [3,6,9,12]]
    rows=[]
    # Source provenance replay patches a generator within its process. Use
    # separate processes to keep independent pages' identities isolated.
    with concurrent.futures.ProcessPoolExecutor(2)as pool:
        for row in pool.map(run,map(str,cases)):
            rows.append(row);(out/'results.json').write_text(json.dumps(rows,indent=2));print(json.dumps(row),flush=True)
    assert all(hashlib.sha256(Path(x['path']).read_bytes()).hexdigest()==x['sha256']for x in frozen)
    assert all(row['passed']for row in rows)
