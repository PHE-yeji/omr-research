"""Actual source-glyph erasures for three new Op53 ordinary-note edits."""
import json,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm')]
from source_accidentals import plan
out=ROOT/'round11/op53-glyph-controls';out.mkdir(exist_ok=True);rows=[]
manifest=json.loads((ROOT/'round11/op53-resumed-pages.json').read_text())
for page,expected in [(4,0),(9,2),(12,1)]:
    entry=next(r for r in manifest if r['page']==page);candidate=Path(entry['candidate'])
    a=json.loads(candidate.with_suffix('.source-accidentals-audit.json').read_text());assert len(a['changes'])==1
    c=a['changes'][0];assert c['new_alter']==expected
    case=ROOT/'round11/op53-full-entrypoint/baseline'/f'page-{page:02}';folder=out/f'page-{page:02}';folder.mkdir(exist_ok=True)
    gray=cv2.imread(str(case/'source.png'),0);x,y,w,h=c['glyph']['box'];gray[y:y+h,x:x+w]=255
    image=folder/'erased-glyph.png';cv2.imwrite(str(image),gray)
    seg=json.loads((candidate.parent/'augmented-segmentation.json').read_text())
    p=plan(image,case/'source.musicxml',case/'tokens.json',seg,ROOT/'accidental-cnn/experiment3/model.pt',a['excluded_reconstructed_measures'])
    (folder/'plan.json').write_text(json.dumps(p,indent=2))
    row={'page':page,'source_glyph_alter_visually_checked':expected,'actual_glyph_erasure_removes_new_change':not p['changes'],
         'passed':not p['changes'],'full_source_step_and_octave_certified':False}
    rows.append(row);(out/'results.json').write_text(json.dumps(rows,indent=2));print(json.dumps(row),flush=True)
