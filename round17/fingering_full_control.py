"""Full reconstruction after erasing the false accidental's source digit."""
import hashlib,json,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_cadenza import build
from fingering_competitor import reject_proposal
OUT=ROOT/'round17/fingering-full-control';OUT.mkdir(exist_ok=True)
c=ROOT/'round16/op27-full-entry-final/baseline/page-05';cache=ROOT/'round17/op27-page05-v3/page-05';g=json.loads((cache/'source-events.json').read_text());s=json.loads((cache/'augmented-segmentation.json').read_text());b=json.loads((cache/'beam-graph.json').read_text());gray=cv2.imread(str(c/'source.png'),0)
h=next(h for a in g['attacks']for h in a['heads']if h.get('visible_glyph_classifier',{}).get('source_fingering_collision'));proof=h['visible_glyph_classifier']['source_fingering_collision'];x,y,w,height=proof['evidence'][0]['glyph']['box']
im=gray.copy();im[y-1:y+height+2,x-1:x+w+2]=255;file=OUT/'erase-fingering.png';cv2.imwrite(str(file),im)
v=build(file,c/'source.musicxml',c/'tokens.json',s,b,ROOT/'accidental-cnn/experiment3/model.pt',True);(OUT/'source-events.json').write_text(json.dumps(v,indent=2))
after=next(hh for a in v['attacks']for hh in a['heads']if hh['head_id']==h['head_id'])
old=json.loads((ROOT/'round15/prior-regression/rhapsody-p5/source-events.json').read_text());ss=json.loads((ROOT/'round14/full-regression/rhapsody-p5/augmented-segmentation.json').read_text());bb=json.loads((ROOT/'round14/fresh-rhapsody-p5-fixed/beam-graph.json').read_text());gg=cv2.imread(old['source'],0)
real=[]
for a in old['attacks']:
    for hh in a['heads']:
        vv=hh.get('visible_glyph_classifier',{})
        if hh['alter']==2 and vv.get('kind')=='double_sharp':real.append({'head_id':hh['head_id'],'rejected':reject_proposal(gg,hh,ss['heads'],bb['unit'],vv.get('previous_head_left_boundary'),'double_sharp') is not None})
result={'before_actual_digit_recognized_as_fingering':bool(proof),'source_head_id':h['head_id'],'before_alter':h['alter'],'after_erasing_fingering_alter':after['alter'],
 'erasing_fingering_preserves_music_pitch':h['alter']==after['alter'],'erased_digit_no_longer_used_as_fingering':not after['visible_glyph_classifier'].get('source_fingering_collision'),
 'actual_prior_double_sharps_preserved':bool(real)and all(not r['rejected']for r in real),'real_double_sharps':real,'reference_used':False}
result['all_pass']=all(result[k]for k in ['before_actual_digit_recognized_as_fingering','erasing_fingering_preserves_music_pitch','erased_digit_no_longer_used_as_fingering','actual_prior_double_sharps_preserved'])
(OUT/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
