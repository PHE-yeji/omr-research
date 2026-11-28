"""Production reader: image translation and missing-head/glyph counterfactuals."""
import copy,json,sys
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_measured_backbone import plan,apply
C=ROOT/'round20/first-inference/baseline/page-04';CACHE=ROOT/'round20/first-inference/page-04';OUT=ROOT/'round21/invariance-controls';OUT.mkdir(exist_ok=True)
s=json.loads((CACHE/'augmented-segmentation.json').read_text());b=json.loads((CACHE/'beam-graph.json').read_text());sp=json.loads((CACHE/'source-events.json').read_text())['octave_spans'];u=b['unit'];gray=cv2.imread(str(C/'source.png'),0);tt=json.loads((C/'tokens.json').read_text());model=ROOT/'accidental-cnn/experiment3/model.pt'
def get(image,seg=s,beams=b,spans=sp,tokens=C/'tokens.json'):
    return plan(image,C/'source.musicxml',tokens,seg,beams,spans,model)
def signature(p):
    return [{'part':r['part'],'measure':r['measure'],'schedule':r['schedule'],'recovery':[{k:v[k]for k in['head_id','pitch','voice','staff']}for v in r['recovery']]}for r in p['proposals']]
original=get(C/'source.png');mi=original['proposals'][0]['measure'];rows=[]
dx,dy=37,23;im=cv2.copyMakeBorder(gray,dy,0,dx,0,cv2.BORDER_CONSTANT,value=255);path=OUT/'translated.png';cv2.imwrite(str(path),im);seg,beams,spans,tokens=copy.deepcopy((s,b,sp,tt))
for staff in seg['staffs']:
    for point in staff['points']:point['source_lines']=[[x+dx,y+dy]for x,y in point['source_lines']]
for h in seg['heads']:h['center']=[h['center'][0]+dx,h['center'][1]+dy]
for voice in tokens:
    for t in voice:
        if t.get('image_coordinates')is not None:t['image_coordinates']=[t['image_coordinates'][0]+dx,t['image_coordinates'][1]+dy]
for beam in beams['beams']:
    beam['x_start']+=dx;beam['x_end']+=dx;beam['intercept']+=dy-beam['slope']*dx
    for a in beam['attacks']:
        a['stem_x']+=dx
        for h in a['heads']:h['head_center']=[h['head_center'][0]+dx,h['head_center'][1]+dy];h['stem_x']+=dx;h['beam_y']+=dy
for span in spans:
    span['x_start']+=dx;span['x_end']+=dx;span['intercept']+=dy-span['slope']*dx
tokens_path=OUT/'translated-tokens.json';tokens_path.write_text(json.dumps(tokens));translated=get(path,seg,beams,spans,tokens_path)
rows.append({'name':'translation-all-source-and-model-geometry','pass':bool(original['proposals'])and signature(original)==signature(translated)})
missing=original['proposals'][0]['recovery'][0];h=s['heads'][missing['head_id']];x,y=h['center'];im=gray.copy();cv2.rectangle(im,(round(x-.6*u),round(y-.5*u)),(round(x+.6*u),round(y+.5*u)),255,-1);path=OUT/'erase-recovered-head.png';cv2.imwrite(str(path),im);r=get(path);rows.append({'name':'erase-actual-recovered-head','pass':not any(p['measure']==mi for p in r['proposals'])})
# Insert the source's genuine natural sign in the otherwise empty sign slot.
# Recognition must not keep claiming absence from the earlier cached image.
events=json.loads((CACHE/'source-events.json').read_text());glyphs=[hh['visible_glyph_classifier']['isolated_source_shape']['glyph']for a in events['attacks']for hh in a['heads']if hh.get('visible_glyph_classifier',{}).get('kind')=='natural'and hh.get('visible_glyph_classifier',{}).get('isolated_source_shape')]
glyph=glyphs[0];xa,ya,w,height=glyph['box'];patch=gray[ya:ya+height,xa:xa+w];im=gray.copy();targetx=round(x-.95*u);targety=round(y-(glyph['pitch_y']-ya));im[targety:targety+height,targetx:targetx+w]=np.minimum(im[targety:targety+height,targetx:targetx+w],patch);path=OUT/'insert-real-natural.png';cv2.imwrite(str(path),im);r=get(path);rows.append({'name':'insert-actual-accidental-before-recovered-head','pass':not any(p['measure']==mi for p in r['proposals'])})
# A JSON plan is itself replayable, not only an in-memory dictionary.
loaded=json.loads(json.dumps(original));out=OUT/'replayed.musicxml';apply(loaded,ROOT/'round20/development-pitch-v1/candidate.musicxml',out)
from xml_events import analyze
_,a=analyze(out);_,bb=analyze(ROOT/'round21/development-v1/candidate.musicxml');rows.append({'name':'serialized-plan-replay','pass':a==bb})
result={'tests':rows,'all_passed':all(r['pass']for r in rows),'reference_used':False};(OUT/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));assert result['all_passed']
