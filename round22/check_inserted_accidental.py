"""A new visible sign must defeat repeated-chord inheritance of its pitch."""
import json,sys
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_mixed_attack_clock import plan
C=ROOT/'round20/first-inference/baseline/page-04';CACHE=ROOT/'round20/first-inference/page-04';OUT=ROOT/'round22/inserted-accidental';OUT.mkdir(exist_ok=True);s=json.loads((ROOT/'round22/lobe-geometry/segmentation.json').read_text());b=json.loads((ROOT/'round22/lobe-geometry/beams.json').read_text());g=json.loads((CACHE/'source-events.json').read_text());base=json.loads((ROOT/'round22/clock-v1/plan.json').read_text())['proposals'][0];im=cv2.imread(str(C/'source.png'),0);u=b['unit']
head=base['recovered_heads'][0];h=s['heads'][head['head_id']];x,y=h['center'];glyph=next(hh['visible_glyph_classifier']['isolated_source_shape']['glyph']for a in g['attacks']for hh in a['heads']if hh.get('visible_glyph_classifier',{}).get('kind')=='natural'and hh.get('visible_glyph_classifier',{}).get('isolated_source_shape'));xa,ya,w,height=glyph['box'];patch=im[ya:ya+height,xa:xa+w].copy();x0=round(x-1.25*u);y0=round(y-(glyph['pitch_y']-ya));im[y0:y0+height,x0:x0+w]=np.minimum(im[y0:y0+height,x0:x0+w],patch);file=OUT/'source-with-natural.png';cv2.imwrite(str(file),im)
p=plan(file,C/'source.musicxml',C/'tokens.json',s,b,g['octave_spans'],ROOT/'accidental-cnn/experiment3/model.pt');passed=not any(pr['measure']==base['measure']for pr in p['proposals']);result={'inserted_genuine_natural_prevents_inheriting_old_pitch':passed,'actual_glyph_source_box':glyph['box'],'destination_box':[x0,y0,w,height],'reference_used':False};(OUT/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result));assert passed
