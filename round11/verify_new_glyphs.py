"""Evaluate all newly proposed ordinary-page glyph alterations against ink."""
import hashlib,json,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'round9')]
from source_accidentals import plan
from run_checks import schema
out=ROOT/'round11/new-glyph-controls';out.mkdir(exist_ok=True)
cases=[('op27',ROOT/'round8/op27-independent-test/baseline/page-06',ROOT/'round8/op27-independent-test/page-06/augmented-segmentation.json',ROOT/'round11/regression/op27/plan.json',[-2,-2,-2]),
 ('nocturne',ROOT/'round7/nocturne-independent-test/baseline/page-03',ROOT/'round7/nocturne-independent-test/page-03/augmented-segmentation.json',ROOT/'round11/regression/nocturne/plan.json',[-2]),
 ('schumann09',ROOT/'heldout-round3/schumann/page-09',None,ROOT/'round11/ordinary/schumann-page-09/plan.json',[0]),
 ('schumann12',ROOT/'heldout-round3/schumann/page-12',None,ROOT/'round11/ordinary/schumann-page-12/plan.json',[0])]
rows=[]
for name,c,segpath,pp,expected in cases:
    original=json.loads(pp.read_text());assert[x['new_alter']for x in original['changes']]==expected
    gray=cv2.imread(str(c/'source.png'),0);folder=out/name;folder.mkdir(exist_ok=True)
    for change in original['changes']:
        x,y,w,h=change['glyph']['box'];gray[y:y+h,x:x+w]=255
    image=folder/'erased-glyphs.png';cv2.imwrite(str(image),gray)
    seg=json.loads((segpath or c/'segmentation.json').read_text())
    counterfactual=plan(image,c/'source.musicxml',c/'tokens.json',seg,ROOT/'accidental-cnn/experiment3/model.pt',original['excluded_reconstructed_measures'])
    (folder/'plan.json').write_text(json.dumps(counterfactual,indent=2))
    row={'case':name,'source_glyph_alterations_visually_checked':expected,
      'scope':'Accidental meaning at baseline-matched head; full staff pitch/register and entire measure outside new claim.',
      'actual_glyph_erasure_removes_all_new_changes':not counterfactual['changes'],'passed':not counterfactual['changes']}
    rows.append(row);(out/'results.json').write_text(json.dumps(rows,indent=2));print(json.dumps(row),flush=True)
valid=schema();files=list((ROOT/'round11/regression').glob('*/candidate.musicxml'))+list((ROOT/'round11/ordinary').glob('*/candidate.musicxml'))
for p in files:valid.assertValid(__import__('lxml').etree.parse(str(p)))
(out/'schema-verification.json').write_text(json.dumps({'validated_candidates':len(files),'xsd_valid':True},indent=2))
