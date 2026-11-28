"""Counterfactual actual scan controls: stale tokens/masks/beam caches stay."""
import copy,hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from partial_source_rhythm import plan
C=ROOT/'round12/pathetique-independent-test/baseline/page-01';CACHE=ROOT/'round12/pathetique-independent-test/page-01'
OUT=ROOT/'round13/pixel-controls';OUT.mkdir(exist_ok=True)
seg=json.loads((CACHE/'augmented-segmentation.json').read_text());beams=json.loads((CACHE/'beam-graph.json').read_text())
gray=cv2.imread(str(C/'source.png'),0);unit=beams['unit'];base=plan(C/'source.png',C/'source.musicxml',C/'tokens.json',seg,beams)
trip=next(p for p in base['proposals']if p['kind']=='partial_measured_triplets');shared=next(p for p in base['proposals']if p['kind']=='shared_head_two_stems')
owned=[ROOT/'rhythm/partial_source_rhythm.py',ROOT/'rhythm/dual_stem_values.py',ROOT/'run_free_cadenza.py']
frozen=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}for p in owned]
(OUT/'frozen.json').write_text(json.dumps(frozen,indent=2));results=[]
def run(name,image,kind,expected,ss=seg,bb=beams,tt=C/'tokens.json'):
    path=OUT/(name+'.png');cv2.imwrite(str(path),image)
    p=plan(path,C/'source.musicxml',tt,ss,bb)
    actual=[x for x in p['proposals']if x['kind']==kind]
    result={'name':name,'kind':kind,'expected_proposals':expected,'actual_proposals':len(actual),'pass':len(actual)==expected,
            'reference_used':False,'stale_model_and_graph_preserved':name!='translated'}
    (OUT/(name+'.json')).write_text(json.dumps({**result,'proposals':p['proposals'],'review':p['review']},indent=2))
    results.append(result);print(json.dumps(result),flush=True)
im=gray.copy();x,y,w,h=trip['printed_digit']['box'];cv2.rectangle(im,(x-2,y-2),(x+w+2,y+h+2),255,-1)
run('erase-printed3',im,'partial_measured_triplets',0)
for gi,g in enumerate(trip['groups']):
    im=gray.copy();rail=g['actual_source_rail'];a,b=rail['x_start'],rail['x_end'];xa=a+.28*(b-a);xb=a+.72*(b-a)
    # All beams at that actual source group, not only one Hough hypothesis.
    yy=[s['y']for st in g['actual_source_stacks']for s in st['strokes']]
    cv2.rectangle(im,(round(xa),round(min(yy)-.4*unit)),(round(xb),round(max(yy)+.4*unit)),255,-1)
    run('erase-beams-'+str(gi+1),im,'partial_measured_triplets',0)
im=gray.copy();x,y=trip['groups'][1]['centers'][1];cv2.ellipse(im,(round(x),round(y)),(round(.7*unit),round(.45*unit)),0,0,360,255,-1)
run('erase-continuation-head',im,'partial_measured_triplets',0)
for direction in ['up','down']:
    im=gray.copy();s=shared['actual_two_stem_evidence'][direction+'_stem'];x=round(s['x']);a=s['head_y']+(.65*unit if direction=='down'else-.65*unit);b=s['free_y']
    cv2.rectangle(im,(x-3,round(min(a,b))),(x+3,round(max(a,b))),255,-1)
    run('erase-shared-'+direction+'-stem',im,'shared_head_two_stems',0)
im=gray.copy();d=shared['actual_two_stem_evidence']['down_stem'];x,y=d['x'],d['free_y']
cv2.polylines(im,[np.array([[x,y],[x-.75*unit,y-.6*unit],[x-.75*unit,y-1.6*unit],[x-.45*unit,y-2*unit]],np.int32)],False,0,round(.22*unit))
run('add-attached-down-flag',im,'shared_head_two_stems',0)
# Translation is an invariance test. Move the image and every source geometry
# consistently, keeping note identity, rhythms, ratios and dimensions intact.
dx,dy=37,23;im=cv2.warpAffine(gray,np.float32([[1,0,dx],[0,1,dy]]),(gray.shape[1]+dx,gray.shape[0]+dy),borderValue=255)
ss=copy.deepcopy(seg);bb=copy.deepcopy(beams)
for h in ss['heads']:h['center']=[h['center'][0]+dx,h['center'][1]+dy]
for s in ss['staffs']:
    for p in s['points']:p['source_lines']=[[x+dx,y+dy]for x,y in p['source_lines']]
for b in bb['beams']:
    b['x_start']+=dx;b['x_end']+=dx;b['intercept']+=dy-b['slope']*dx
    for a in b['attacks']:
        a['stem_x']+=dx
        for h in a['heads']:
            h['head_center']=[h['head_center'][0]+dx,h['head_center'][1]+dy];h['stem_x']+=dx;h['beam_y']+=dy
        st=a.get('stroke_evidence',{});st['source_x']=st.get('source_x',0)+dx
        for stroke in st.get('strokes',[]):
            for k in ['y','start','end']:stroke[k]+=dy
tt=json.loads((C/'tokens.json').read_text())
for voice in tt:
    for t in voice:
        if t.get('image_coordinates')is not None:t['image_coordinates']=[t['image_coordinates'][0]+dx,t['image_coordinates'][1]+dy]
tp=OUT/'translated-tokens.json';tp.write_text(json.dumps(tt))
run('translated',im,'partial_measured_triplets',1,ss,bb,tp)
run('translated-shared',im,'shared_head_two_stems',1,ss,bb,tp)
assert all(hashlib.sha256(Path(p['path']).read_bytes()).hexdigest()==p['sha256']for p in frozen)
(OUT/'results.json').write_text(json.dumps({'results':results,'all_pass':all(r['pass']for r in results),'frozen':frozen},indent=2))
assert all(r['pass']for r in results)
