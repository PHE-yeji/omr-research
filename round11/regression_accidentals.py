"""Apply ordinary-note pass to prior candidates; preserve reconstructed runs."""
import hashlib,json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm')]
from source_accidentals import plan,apply
cases=[('arabesque',ROOT/'round9/arabesque-independent-test/baseline/page-01',ROOT/'round9/arabesque-independent-test/page-01'),
 ('op27',ROOT/'round8/op27-independent-test/baseline/page-06',ROOT/'round8/op27-independent-test/page-06'),
 ('nocturne',ROOT/'round7/nocturne-independent-test/baseline/page-03',ROOT/'round7/nocturne-independent-test/page-03'),
 ('rhapsody-p2',ROOT/'round5/rhapsody-test/baseline/page-02',ROOT/'round5/rhapsody-test/page-02'),
 ('rhapsody-p5',ROOT/'round5/rhapsody-test/baseline/page-05',ROOT/'round5/rhapsody-test/page-05'),
 ('liebestraum-p2',ROOT.parent/'reuse-validation/runs/liebestraum3-p02',ROOT/'round6/regression-p2-run1/liebestraum3-p02'),
 ('liebestraum-p5',ROOT.parent/'reuse-validation/runs/liebestraum3-p05',ROOT/'round6/regression-p5-run1/liebestraum3-p05')]
out=ROOT/'round11/regression';out.mkdir(exist_ok=True)
paths=sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py'))+[ROOT/'run_free_cadenza.py',ROOT/'accidental-cnn/glyph_reader.py',ROOT/'accidental-cnn/experiment3/model.pt']
frozen=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in paths];(out/'frozen.json').write_text(json.dumps(frozen,indent=2));rows=[]
for name,c,cache in cases:
    start=time.perf_counter();folder=out/name;folder.mkdir(exist_ok=True)
    g=json.loads((ROOT/'round10/checks-final'/name/'source-events.json').read_text());seg=json.loads((cache/'augmented-segmentation.json').read_text())
    p=plan(c/'source.png',c/'source.musicxml',c/'tokens.json',seg,ROOT/'accidental-cnn/experiment3/model.pt',g['targets'])
    (folder/'plan.json').write_text(json.dumps(p,indent=2))
    a=apply(p,ROOT/'round10/checks-final'/name/'candidate.musicxml',folder/'candidate.musicxml')
    (folder/'source-events.json').write_text(json.dumps(g,indent=2))
    row={'case':name,'changed_notes':a['applied_changes'],'changes':[{k:x[k]for k in ['measure','staff','onset','step','octave','original_alter','new_alter']}for x in a['changes']],
      'reconstructed_measures_excluded':g['targets'],'source_accuracy_of_new_changes_certified':False,'seconds':round(time.perf_counter()-start,2)}
    rows.append(row);(out/'results.json').write_text(json.dumps(rows,indent=2));print(json.dumps(row),flush=True)
assert all(hashlib.sha256(Path(x['path']).read_bytes()).hexdigest()==x['sha256']for x in frozen)
