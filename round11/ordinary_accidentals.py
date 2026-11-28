"""Ordinary-source pass on existing eight negative-control pages."""
import hashlib,json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm')]
from source_accidentals import plan,apply
out=ROOT/'round11/ordinary';out.mkdir(exist_ok=True)
paths=sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py'))+[ROOT/'run_free_cadenza.py']
frozen=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in paths];(out/'frozen.json').write_text(json.dumps(frozen,indent=2));rows=[]
cases=[ROOT/'heldout'/f'debussy-clair-de-lune-p{i:02}'for i in[1,3,5,6]]+[ROOT/'heldout-round3/schumann'/f'page-{i:02}'for i in[3,6,9,12]]
for c in cases:
    start=time.perf_counter();name=c.name if c.parent.name!='schumann'else'schumann-'+c.name
    folder=out/name;folder.mkdir(exist_ok=True);seg=json.loads((c/'segmentation.json').read_text())
    p=plan(c/'source.png',c/'source.musicxml',c/'tokens.json',seg,ROOT/'accidental-cnn/experiment3/model.pt')
    (folder/'plan.json').write_text(json.dumps(p,indent=2));a=apply(p,c/'source.musicxml',folder/'candidate.musicxml')
    row={'case':name,'changed_notes':a['applied_changes'],'changes':[{k:x[k]for k in['measure','staff','onset','step','octave','original_alter','new_alter']}for x in p['changes']],
      'new_changes_source_verified':False,'whole_page_accuracy_claimed':False,'seconds':round(time.perf_counter()-start,2)}
    rows.append(row);(out/'results.json').write_text(json.dumps(rows,indent=2));print(json.dumps(row),flush=True)
assert all(hashlib.sha256(Path(x['path']).read_bytes()).hexdigest()==x['sha256']for x in frozen)
