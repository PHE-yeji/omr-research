import copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round25'))
from independent_stem_roles import read,plan,apply
C=ROOT/'round20/first-inference/baseline/page-04';CACHE=ROOT/'round20/first-inference/page-04';OUT=ROOT/'round25/role-controls';OUT.mkdir(exist_ok=True)
s=json.loads((CACHE/'augmented-segmentation.json').read_text());b=json.loads((CACHE/'beam-graph.json').read_text());sp=json.loads((CACHE/'source-events.json').read_text())['octave_spans'];tt=json.loads((C/'tokens.json').read_text());gray=cv2.imread(str(C/'source.png'),0);u=b['unit'];base=plan(C/'source.png',C/'source.musicxml',C/'tokens.json',s,b,sp);assert len(base['proposals'])==1
pr=base['proposals'][0]['proof'];hid=pr['head_id'];si=pr['staff_index'];ss=pr['stem'];comp=s['heads'][pr['companion_head_id']];head=s['heads'][hid];ds=pr['companion_stem'];rows=[]
def check(name,mutate,expected):
    im=gray.copy();mutate(im);cv2.imwrite(str(OUT/(name+'.png')),im);actual=read(im,hid,s,b,si)is not None;row={'name':name,'expected':expected,'actual':actual,'pass':actual==expected,'actual_source_pixels':True};rows.append(row);print(json.dumps(row),flush=True)
def box(im,x,y,wx,hy):cv2.rectangle(im,(round(x-wx),round(y-hy)),(round(x+wx),round(y+hy)),255,-1)
check('unmodified',lambda im:None,True)
check('erase-filled-target-head',lambda im:box(im,*head['center'],.65*u,.38*u),False)
check('erase-independent-up-stem',lambda im:box(im,ss['x'],head['center'][1]-1.25*u,.16*u,.35*u),False)
check('erase-companion-head',lambda im:box(im,*comp['center'],.7*u,.4*u),False)
check('erase-companion-down-stem',lambda im:box(im,ds['x'],comp['center'][1]+2.2*u,.16*u,.35*u),False)
rail=pr['companion_beams'][0]['proof']['actual_rails'][0]
check('erase-companion-rail',lambda im:cv2.line(im,(round(rail['x_start']),round(rail['slope']*rail['x_start']+rail['intercept'])),(round(rail['x_end']),round(rail['slope']*rail['x_end']+rail['intercept'])),255,round(.8*u)),False)
stroke=pr['original_false_stack']['strokes'][0];y=(stroke['start']+stroke['end'])/2
check('connect-upper-stripe-to-stem',lambda im:cv2.line(im,(round(comp['center'][0]),round(y)),(round(ss['x']+.2*u),round(y)),0,round(.45*u)),False)
check('add-real-right-beam',lambda im:cv2.line(im,(round(ss['x']),round(ss['free_y']+.2*u)),(round(ss['x']+1.3*u),round(ss['free_y']+.2*u)),0,round(.45*u)),False)
check('connect-lower-head-to-opposite-stem',lambda im:cv2.line(im,(round(ds['x']),round(head['center'][1])),(round(head['center'][0]),round(head['center'][1])),0,round(.6*u)),False)
check('add-real-augmentation-dot',lambda im:cv2.circle(im,(round(head['center'][0]+1.25*u),round(head['center'][1]-.5*u)),round(.2*u),0,-1),False)
check('erase-empty-margin',lambda im:box(im,40,40,10,10),True)
dx,dy=37,23;file=OUT/'translated.png';cv2.imwrite(str(file),cv2.copyMakeBorder(gray,dy,0,dx,0,cv2.BORDER_CONSTANT,value=255));seg,beams,spans,tokens=copy.deepcopy((s,b,sp,tt))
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
for span in spans:span['x_start']+=dx;span['x_end']+=dx;span['intercept']+=dy-span['slope']*dx
tp=OUT/'translated-tokens.json';tp.write_text(json.dumps(tokens));q=plan(file,C/'source.musicxml',tp,seg,beams,spans)
signature=lambda p:[{k:r[k]for k in ['note_ordinal','token_index','part','measure','pitch','onset','new_duration']}for r in p['proposals']]
rows.append({'name':'complete-image-and-geometry-translation','pass':signature(base)==signature(q)})
apply(json.loads(json.dumps(base)),ROOT/'round24/runner-page04/page-04/source.candidate.musicxml',OUT/'replayed.musicxml');rows.append({'name':'serialized-plan-replay','pass':(OUT/'replayed.musicxml').read_bytes()==(ROOT/'round25/roles-v1/candidate.musicxml').read_bytes()})
apply(base,ROOT/'round25/roles-v1/candidate.musicxml',OUT/'already-correct.musicxml');rows.append({'name':'already-correct-candidate-preserved','pass':(OUT/'already-correct.musicxml').read_bytes()==(ROOT/'round25/roles-v1/candidate.musicxml').read_bytes()})
from score_mapping import read_notes
root=ET.parse(ROOT/'round24/runner-page04/page-04/source.candidate.musicxml').getroot();target=next(n for n in read_notes(root)if n['measure']==4 and n['staff']=='2'and n['onset']=='1/2'and n['step']=='F');ET.SubElement(target['node'],'tie',type='start');f=OUT/'with-existing-tie.musicxml';ET.ElementTree(root).write(f,encoding='utf-8',xml_declaration=True);audit=apply(base,f,OUT/'tie-preserved.musicxml');rows.append({'name':'existing-tied-role-requires-separate-resolution','pass':not audit['changes']and f.read_bytes()==(OUT/'tie-preserved.musicxml').read_bytes()})
result={'tests':rows,'passed':sum(r['pass']for r in rows),'total':len(rows),'all_passed':all(r['pass']for r in rows),'reference_used':False};(OUT/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));assert result['all_passed']
