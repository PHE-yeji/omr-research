"""Investigate absolute-size competition for an actual midbar clef; no edits."""
import json,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round42';sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
s=(ROOT/'rhythm/source_clef_context.py').read_text(encoding='utf-8');s=s[:s.index("if __name__=='__main__':")];assert s.count('[.9,.95,1,1.05,1.1]')==1;s=s.replace('[.9,.95,1,1.05,1.1]','[.65,.7,.75,.8,.85,.9,.95,1,1.05,1.1]');namespace={'__file__':str(ROOT/'rhythm/source_clef_context.py'),'__name__':'diagnostic_smaller_clef'};exec(compile(s,'diagnostic-smaller-clef-only.py','exec'),namespace)
load=lambda p:json.loads(Path(p).read_text());run=ROOT/'round41/entrypoint-final';g=cv2.imread(str(run/'baseline/page-03/source.png'),0);seg=load(run/'page-03/augmented-segmentation.json');token=load(run/'baseline/page-03/tokens.json')[0][364];r=namespace['read'](g,seg['staffs'][6],token['image_coordinates']);r.update(diagnostic_only=True,candidate_not_modified=True,source_primary_code_not_modified=True);(OUT/'next-source44-smaller-clef-competition.json').write_text(json.dumps(r,indent=2));print(json.dumps({k:r[k]for k in ['accepted','sign','line','octave_change','scale','font','iou','margin','box']},indent=2))
