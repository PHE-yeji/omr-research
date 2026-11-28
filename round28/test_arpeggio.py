import copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round28'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_arpeggio import plan,apply
C=ROOT/'round20/first-inference/baseline/page-04';CACHE=ROOT/'round20/first-inference/page-04';OUT=ROOT/'round28/controls';OUT.mkdir(exist_ok=True);s=json.loads((CACHE/'augmented-segmentation.json').read_text());b=json.loads((CACHE/'beam-graph.json').read_text());sp=json.loads((CACHE/'source-events.json').read_text())['octave_spans'];tt=json.loads((C/'tokens.json').read_text());g=cv2.imread(str(C/'source.png'),0);u=b['unit'];p=plan(C/'source.png',C/'source.musicxml',C/'tokens.json',s,b,sp);assert len(p['proposals'])==1;pr=p['proposals'][0];x,y,w,h=pr['actual_wavy_line']['source_box'];rows=[]
def check(name,mutate,expected):
    im=g.copy();mutate(im);file=OUT/(name+'.png');cv2.imwrite(str(file),im);q=plan(file,C/'source.musicxml',C/'tokens.json',s,b,sp);actual=bool(q['proposals']);rows.append({'name':name,'pass':actual==expected,'expected':expected,'actual':actual,'actual_source_pixels':True})
check('actual-source',lambda im:None,True)
check('erase-wavy-line',lambda im:cv2.rectangle(im,(x,y),(x+w,y+h),255,-1),False)
def straight(im):cv2.rectangle(im,(x,y),(x+w,y+h),255,-1);cv2.line(im,(x+w//2,y),(x+w//2,y+h),0,3)
check('replace-by-straight-line',straight,False)
check('erase-middle-wave',lambda im:cv2.rectangle(im,(x,y+h//2-round(.6*u)),(x+w,y+h//2+round(.6*u)),255,-1),False)
for j,hid in enumerate(pr['head_ids']):
    hx,hy=s['heads'][hid]['center'];check('erase-chord-head-'+str(j),lambda im,hx=hx,hy=hy:cv2.rectangle(im,(round(hx-.65*u),round(hy-.35*u)),(round(hx+.65*u),round(hy+.35*u)),255,-1),False)
ss=pr['source_stems']['actual_shared_stems'][0];hy=max(s['heads'][hid]['center'][1]for hid in pr['head_ids']);mid=(hy+ss['free_y'])/2;check('break-shared-stem',lambda im:cv2.rectangle(im,(round(ss['x']-.18*u),round(mid-.3*u)),(round(ss['x']+.18*u),round(mid+.3*u)),255,-1),False)
candidate=ROOT/'round27/entrypoints/new-page-on/page-04/source.candidate.musicxml';a=apply(json.loads(json.dumps(p)),candidate,OUT/'candidate.musicxml');assert a['changes'][0]['members_annotated']==2
rows.append({'name':'serialized-plan-replay','pass':(OUT/'candidate.musicxml').read_bytes()==(ROOT/'round27/arpeggio-prototype/candidate.musicxml').read_bytes()})
a=apply(p,OUT/'candidate.musicxml',OUT/'reapplied.musicxml');rows.append({'name':'existing-complete-arpeggio-preserved','pass':not a['changes']and(OUT/'candidate.musicxml').read_bytes()==(OUT/'reapplied.musicxml').read_bytes()})
# Perturb all image, token, beam and staff geometry together; rebuilding a
# rule around absolute coordinates must fail this control.
dx,dy=37,23;file=OUT/'translated.png';cv2.imwrite(str(file),cv2.copyMakeBorder(g,dy,0,dx,0,cv2.BORDER_CONSTANT,value=255));seg,beams,spans,tokens=copy.deepcopy((s,b,sp,tt))
for st in seg['staffs']:
    for point in st['points']:point['source_lines']=[[x+dx,y+dy]for x,y in point['source_lines']]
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
tp=OUT/'translated-tokens.json';tp.write_text(json.dumps(tokens));q=plan(file,C/'source.musicxml',tp,seg,beams,spans);sig=lambda pp:[{k:pr[k]for k in ['part','measure','staff','voice','onset','duration','pitches']}for pr in pp['proposals']];rows.append({'name':'complete-image-and-geometry-translation','pass':sig(p)==sig(q)})
def mutate_candidate(name,change):
    root=ET.parse(candidate).getroot();m=root.findall('part/measure')[pr['measure']-1];nn=[n for n in m.findall('note')if n.findtext('voice')==pr['voice']and n.findtext('staff')==pr['staff']][:3];assert len(nn)==3;change(nn);file=OUT/(name+'.musicxml');ET.ElementTree(root).write(file,encoding='utf-8',xml_declaration=True);a=apply(p,file,OUT/(name+'-after.musicxml'));rows.append({'name':name,'pass':not a['changes']and file.read_bytes()==(OUT/(name+'-after.musicxml')).read_bytes(),'refusal':a['not_applied']})
mutate_candidate('prior-source-pitch-change',lambda nn:setattr(nn[0].find('pitch/octave'),'text','3'))
mutate_candidate('prior-source-duration-change',lambda nn:setattr(nn[0].find('duration'),'text',str(int(nn[0].findtext('duration'))*2)))
mutate_candidate('prior-source-chord-role-change',lambda nn:nn[1].remove(nn[1].find('chord')))
def conflicting(nn):
    ns=nn[0].find('notations')
    if ns is None:ns=ET.SubElement(nn[0],'notations')
    ET.SubElement(ns,'non-arpeggiate',type='top')
mutate_candidate('existing-non-arpeggiate-protected',conflicting)
def direction(nn):
    ns=nn[-1].find('notations');a=ns.find('arpeggiate');assert a is not None;a.set('direction','down')
mutate_candidate('existing-explicit-direction-protected',direction)
result={'tests':rows,'passed':sum(r['pass']for r in rows),'total':len(rows),'all_passed':all(r['pass']for r in rows),'reference_used':False};(OUT/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));assert result['all_passed']
