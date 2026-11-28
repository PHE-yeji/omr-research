import copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round26'))
from polyphonic_source_clock import plan,apply
C=ROOT/'round20/first-inference/baseline/page-04';CACHE=ROOT/'round20/first-inference/page-04';OUT=ROOT/'round26/clock-controls';OUT.mkdir(exist_ok=True)
s=json.loads((CACHE/'augmented-segmentation.json').read_text());b=json.loads((CACHE/'beam-graph.json').read_text());sp=json.loads((CACHE/'source-events.json').read_text())['octave_spans'];tt=json.loads((C/'tokens.json').read_text());g=cv2.imread(str(C/'source.png'),0);u=b['unit'];base=plan(C/'source.png',C/'source.musicxml',C/'tokens.json',s,b,sp);assert len(base['proposals'])==1;p=base['proposals'][0];rows=[]
def edit(name,mutate,expected):
    im=g.copy();mutate(im);file=OUT/(name+'.png');cv2.imwrite(str(file),im);q=plan(file,C/'source.musicxml',C/'tokens.json',s,b,sp);actual=any(r['measure']==p['measure']for r in q['proposals']);row={'name':name,'expected':expected,'actual':actual,'pass':actual==expected,'actual_source_pixels':True};rows.append(row);print(json.dumps(row),flush=True)
def box(im,bb,padding=0):
    x,y,w,h=bb;cv2.rectangle(im,(round(x-padding),round(y-padding)),(round(x+w+padding),round(y+h+padding)),255,-1)
def head(im,hid):
    h=s['heads'][hid];x,y=h['center'];box(im,[x-.8*u,y-.45*u,1.6*u,.9*u])
edit('unmodified-source',lambda im:None,True)
digit=p['numbered_tuplets'][0]['digit']['box'];edit('erase-printed-tuplet-digit',lambda im:box(im,digit,2),False)
def replace_digit(im):
    box(im,digit,2);font=ImageFont.truetype(str(ROOT/'accidental-cnn/fonts/Bravura.otf'),round(4*u));can=Image.new('L',(90,90),255);d=ImageDraw.Draw(can);bb=d.textbbox((0,0),chr(0xe882),font=font);d.text((3-bb[0],3-bb[1]),chr(0xe882),font=font,fill=0);a=np.asarray(can);yy,xx=np.where(a<150);crop=a[yy.min():yy.max()+1,xx.min():xx.max()+1];x,y,w,h=digit;im[y:y+crop.shape[0],x:x+crop.shape[1]]=crop
edit('replace-digit-with-actual-two',replace_digit,False)
for rest in p['rests']:edit('erase-actual-'+rest['type']+'-rest',lambda im,r=rest:box(im,r['proof']['box'],2),False)
last=next(r for r in p['notes']if r['was_grace']and not r['small']);edit('erase-normal-sized-former-grace-head',lambda im:head(im,last['head_id']),False)
small=next(r for r in p['notes']if r['small']);edit('erase-real-small-note-head',lambda im:head(im,small['head_id']),False)
ordinary=next(r for r in p['notes']if r['type']=='quarter'and not r['small']);edit('erase-sustained-head',lambda im:head(im,ordinary['head_id']),False)
pair=next(v for v in p['short_source_beams']if set(v['heads'])==set(p['small_groups'][0]['head_ids']));rail=pair['actual_rail']
edit('erase-small-group-beam',lambda im:cv2.line(im,(round(rail['x_start']),round(rail['slope']*rail['x_start']+rail['intercept'])),(round(rail['x_end']),round(rail['slope']*rail['x_end']+rail['intercept'])),255,round(1.5*u)),False)
flag=next(r['value']['flag']for r in p['notes']if 'flag'in r['value']);edit('erase-actual-down-flag',lambda im:box(im,flag['actual_flag_box'],1),False)
for staff in ['1','2']:
    group=max([v for v in p['source_beams']if all(next(r for r in p['notes']if r['head_id']==hid)['staff']==staff for hid in v['head_ids'])],key=lambda v:len(v['head_ids']));rail=group['proof']['actual_rails'][0];mid=(rail['x_start']+rail['x_end'])/2
    edit('break-staff-'+staff+'-main-rail',lambda im,r=rail,x=mid:cv2.line(im,(round(x-1.5*u),round(r['slope']*(x-1.5*u)+r['intercept'])),(round(x+1.5*u),round(r['slope']*(x+1.5*u)+r['intercept'])),255,round(.85*u)),False)
slot=p['discarded_unproved_decoder_rests'][0]['source_slot'];edit('insert-ink-into-phantom-rest-slot',lambda im:cv2.line(im,(slot[0],slot[1]),(slot[2],slot[3]),0,5),False)
edit('erase-empty-margin',lambda im:cv2.rectangle(im,(25,25),(55,55),255,-1),True)
dx,dy=37,23;file=OUT/'translated.png';cv2.imwrite(str(file),cv2.copyMakeBorder(g,dy,0,dx,0,cv2.BORDER_CONSTANT,value=255));seg,beams,spans,tokens=copy.deepcopy((s,b,sp,tt))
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
signature=lambda p:[{'measure':r['measure'],'notes':[{k:n[k]for k in ['head_id','voice','pitch','small','type','dots','onset','duration','ratio']}for n in r['notes']]}for r in p['proposals']]
rows.append({'name':'complete-image-geometry-translation','pass':signature(base)==signature(q)})
candidate=ROOT/'round25/entrypoints/new-page-on/page-04/source.candidate.musicxml';apply(json.loads(json.dumps(base)),candidate,OUT/'replayed.musicxml');rows.append({'name':'serialized-plan-replay','pass':(OUT/'replayed.musicxml').read_bytes()==(ROOT/'round26/clock-v1/candidate.musicxml').read_bytes()})
apply(base,ROOT/'round26/clock-v1/candidate.musicxml',OUT/'already-correct.musicxml');rows.append({'name':'already-correct-candidate-preserved','pass':(OUT/'already-correct.musicxml').read_bytes()==(ROOT/'round26/clock-v1/candidate.musicxml').read_bytes()})
root=ET.parse(candidate).getroot();m=root.findall('part/measure')[p['measure']-1];n=next(n for n in m.findall('note')if n.findtext('pitch/step')=='D');n.find('pitch/octave').text='6';file=OUT/'prior-pitch-edit.musicxml';ET.ElementTree(root).write(file,encoding='utf-8',xml_declaration=True);a=apply(base,file,OUT/'preserved-pitch.musicxml');rows.append({'name':'prior-candidate-source-pitch-edit-preserved','pass':not a['changes']and file.read_bytes()==(OUT/'preserved-pitch.musicxml').read_bytes()})
result={'tests':rows,'passed':sum(r['pass']for r in rows),'total':len(rows),'all_passed':all(r['pass']for r in rows),'reference_used':False};(OUT/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));assert result['all_passed']
