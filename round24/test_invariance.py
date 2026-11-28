import copy,json,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round24'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from beam_identity_pitch import plan,apply
C=ROOT/'round20/first-inference/baseline/page-04';CACHE=ROOT/'round20/first-inference/page-04';OUT=ROOT/'round24/invariance';OUT.mkdir(exist_ok=True);s=json.loads((CACHE/'augmented-segmentation.json').read_text());b=json.loads((CACHE/'beam-graph.json').read_text());sp=json.loads((CACHE/'source-events.json').read_text())['octave_spans'];tokens=json.loads((C/'tokens.json').read_text());model=ROOT/'accidental-cnn/experiment3/model.pt';gray=cv2.imread(str(C/'source.png'),0)
original=plan(C/'source.png',C/'source.musicxml',C/'tokens.json',s,b,sp,model)
def signature(p):return sorted((r['token_index'],r['head_id'],r['new_step'],r['new_alter'],r['new_octave'])for r in p['proposals'])
dx,dy=37,23;file=OUT/'translated.png';cv2.imwrite(str(file),cv2.copyMakeBorder(gray,dy,0,dx,0,cv2.BORDER_CONSTANT,value=255));seg,beams,spans,tt=copy.deepcopy((s,b,sp,tokens))
for staff in seg['staffs']:
    for point in staff['points']:point['source_lines']=[[x+dx,y+dy]for x,y in point['source_lines']]
for head in seg['heads']:head['center']=[head['center'][0]+dx,head['center'][1]+dy]
for voice in tt:
    for t in voice:
        if t.get('image_coordinates')is not None:t['image_coordinates']=[t['image_coordinates'][0]+dx,t['image_coordinates'][1]+dy]
for beam in beams['beams']:
    beam['x_start']+=dx;beam['x_end']+=dx;beam['intercept']+=dy-beam['slope']*dx
    for a in beam['attacks']:
        a['stem_x']+=dx
        for h in a['heads']:h['head_center']=[h['head_center'][0]+dx,h['head_center'][1]+dy];h['stem_x']+=dx;h['beam_y']+=dy
for span in spans:span['x_start']+=dx;span['x_end']+=dx;span['intercept']+=dy-span['slope']*dx
tok=OUT/'translated-tokens.json';tok.write_text(json.dumps(tt));translated=plan(file,C/'source.musicxml',tok,seg,beams,spans,model);rows=[{'name':'full-source-and-geometry-translation','pass':signature(original)==signature(translated)}]
p=json.loads(json.dumps(original));apply(p,ROOT/'round23/runner-page04/page-04/source.candidate.musicxml',OUT/'replayed.musicxml');rows.append({'name':'serialized-plan-replay','pass':(OUT/'replayed.musicxml').read_bytes()==(ROOT/'round24/pitch-v1/candidate.musicxml').read_bytes()});result={'tests':rows,'all_passed':all(r['pass']for r in rows)};(OUT/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));assert result['all_passed']
