import copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round29'))
from closed_octave_transfer import plan,apply
from beam_corner_evidence import read as fragment
C=ROOT/'round28/unseen-op62/first-inference/baseline/page-06';OUT=ROOT/'round29/controls';OUT.mkdir(exist_ok=True);s=json.loads((C/'segmentation.json').read_text());tt=json.loads((C/'tokens.json').read_text());g=cv2.imread(str(C/'source.png'),0);p=plan(C/'source.png',C/'source.musicxml',C/'tokens.json',s);assert len(p['transactions'])==1;tx=p['transactions'][0];span=tx['source_spans'][0];u=span['unit'];false=p['disproved_beam_fragments'][0];hid=false['head_id'];head=s['heads'][hid];rows=[]
def check(name,mutate,expected,seg=None):
    im=g.copy();mutate(im);file=OUT/(name+'.png');cv2.imwrite(str(file),im);q=plan(file,C/'source.musicxml',C/'tokens.json',s if seg is None else seg);actual=bool(q['transactions']);rows.append({'name':name,'expected':expected,'actual':actual,'pass':actual==expected,'reference_used':False,'source_pixels':True});print(json.dumps(rows[-1]),flush=True)
check('unmodified-source',lambda im:None,True)
x,y,w,h=span['digit_box'];check('erase-actual-eight-digit',lambda im:cv2.rectangle(im,(x-2,y-2),(x+w+2,y+h+2),255,-1),False)
x,y,w,h=span['hook_box'];check('erase-actual-terminal-hook',lambda im:cv2.rectangle(im,(x-2,y-2),(x+w+2,y+h+2),255,-1),False)
def erase_dashes(im):
    for x,y,w,h in span['dash_boxes']:cv2.rectangle(im,(x-1,y-1),(x+w+1,y+h+1),255,-1)
check('erase-real-octave-line',erase_dashes,False)
h1=s['heads'][tx['notes'][3]['head_id']];hx,hy=h1['center'];check('erase-one-assigned-source-head',lambda im:cv2.rectangle(im,(round(hx-.8*u),round(hy-.5*u)),(round(hx+.8*u),round(hy+.5*u)),255,-1),False)
rail=false['source_non_head_evidence']['actual_long_thick_rail'];fx,fy=head['center'];check('erase-rail-needed-to-disprove-fragment',lambda im:cv2.line(im,(round(rail['x_start']),round(rail['slope']*rail['x_start']+rail['intercept'])),(round(rail['x_end']),round(rail['slope']*rail['x_end']+rail['intercept'])),255,round(.9*u)),False)
check('insert-real-oval-at-fragment-center',lambda im:cv2.ellipse(im,(round(fx),round(fy)),(round(.6*u),round(.4*u)),-20,0,360,0,-1),False)
seg=copy.deepcopy(s);seg['heads'][hid]['size']=[.7*u,.6*u];check('cue-sized-hypothesis-is-not-disproved',lambda im:None,False,seg)
seg=copy.deepcopy(s);nx,ny=round((span['x_start']+span['x_end'])/2),575;seg['heads'].append({'center':[nx,ny],'size':[.95*u,.65*u]})
check('unrecognized-real-source-head-keeps-gate-closed',lambda im:cv2.ellipse(im,(nx,ny),(round(.48*u),round(.32*u)),-20,0,360,0,-1),False,seg)
check('erase-empty-margin',lambda im:cv2.rectangle(im,(20,20),(40,40),255,-1),True)
dx,dy=37,23;file=OUT/'translated.png';cv2.imwrite(str(file),cv2.copyMakeBorder(g,dy,0,dx,0,cv2.BORDER_CONSTANT,value=255));seg,tokens=copy.deepcopy((s,tt))
for st in seg['staffs']:
    for point in st['points']:point['source_lines']=[[x+dx,y+dy]for x,y in point['source_lines']]
for h in seg['heads']:h['center']=[h['center'][0]+dx,h['center'][1]+dy]
for voice in tokens:
    for t in voice:
        if t.get('image_coordinates')is not None:t['image_coordinates']=[t['image_coordinates'][0]+dx,t['image_coordinates'][1]+dy]
tp=OUT/'translated-tokens.json';tp.write_text(json.dumps(tokens));q=plan(file,C/'source.musicxml',tp,seg);signature=lambda pp:[[(r['original_identity'],r['new_octave'])for r in tx['notes']]for tx in pp['transactions']];rows.append({'name':'complete-source-and-geometry-translation','pass':signature(p)==signature(q)})
candidate=ROOT/'round28/unseen-op62/first-inference/page-06/source.candidate.musicxml';apply(json.loads(json.dumps(p)),candidate,OUT/'replayed.musicxml');rows.append({'name':'serialized-plan-replay','pass':(OUT/'replayed.musicxml').read_bytes()==(ROOT/'round29/op62-v1/candidate.musicxml').read_bytes()});audit=apply(p,OUT/'replayed.musicxml',OUT/'again.musicxml');rows.append({'name':'already-correct-span-preserved','pass':not audit['changes']and(OUT/'again.musicxml').read_bytes()==(OUT/'replayed.musicxml').read_bytes()})
from score_mapping import read_notes
def candidate_test(name,mutate):
    root=ET.parse(candidate).getroot();nn=read_notes(root);identity=tx['notes'][0]['original_identity'];target=next(n for n in nn if all(n[k]==v for k,v in identity.items()));mutate(root,target['node']);file=OUT/(name+'.musicxml');ET.ElementTree(root).write(file,encoding='utf-8',xml_declaration=True);audit=apply(p,file,OUT/(name+'-after.musicxml'));rows.append({'name':name,'pass':not audit['changes']and file.read_bytes()==(OUT/(name+'-after.musicxml')).read_bytes(),'refusal':audit['not_applied']})
candidate_test('prior-octave-conflict-withholds-whole-span',lambda root,n:setattr(n.find('pitch/octave'),'text','3'))
candidate_test('prior-time-change-withholds-whole-span',lambda root,n:setattr(n.find('duration'),'text',str(int(n.findtext('duration'))*2)))
def existing(root,node):
    m=root.find('part').findall('measure')[1];d=ET.Element('direction');dt=ET.SubElement(d,'direction-type');ET.SubElement(dt,'octave-shift',type='up',size='8');ET.SubElement(d,'staff').text='1';m.insert(0,d)
candidate_test('existing-octave-layout-not-overwritten',existing)
result={'tests':rows,'passed':sum(r['pass']for r in rows),'total':len(rows),'all_passed':all(r['pass']for r in rows),'reference_used':False};(OUT/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));assert result['all_passed']
