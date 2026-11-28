import copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round27'))
from anchor_source_clock import plan,apply
from grace_slash import read as slash
C=ROOT/'round20/first-inference/baseline/page-04';CACHE=ROOT/'round20/first-inference/page-04';OUT=ROOT/'round27/clock-controls';OUT.mkdir(exist_ok=True)
s=json.loads((CACHE/'augmented-segmentation.json').read_text());b=json.loads((CACHE/'beam-graph.json').read_text());sp=json.loads((CACHE/'source-events.json').read_text())['octave_spans'];tt=json.loads((C/'tokens.json').read_text());g=cv2.imread(str(C/'source.png'),0);u=b['unit'];model=ROOT/'accidental-cnn/experiment3/model.pt';base=plan(C/'source.png',C/'source.musicxml',C/'tokens.json',s,b,sp,model);assert len(base['proposals'])==1;p=base['proposals'][0];seg=base['local_segmentation'];rows=[]
def check(name,mutate,expected):
    im=g.copy();mutate(im);file=OUT/(name+'.png');cv2.imwrite(str(file),im);q=plan(file,C/'source.musicxml',C/'tokens.json',s,b,sp,model);actual=any(r['measure']==p['measure']for r in q['proposals']);row={'name':name,'expected':expected,'actual':actual,'pass':actual==expected,'actual_source_pixels':True,'reference_used':False};rows.append(row);print(json.dumps(row),flush=True)
def headbox(im,hid):
    x,y=seg['heads'][hid]['center'];cv2.rectangle(im,(round(x-.7*u),round(y-.4*u)),(round(x+.7*u),round(y+.4*u)),255,-1)
check('unmodified-source',lambda im:None,True)
recovered=p['recovered_heads'][0];check('erase-missing-source-head',lambda im:headbox(im,recovered['head_id']),False)
for staff in ['1','2']:
    group=max([r for r in p['groups']if r['context'][2]==staff],key=lambda r:len(r['attacks']));rail=group['proof']['actual_rails'][0];middle=(rail['x_start']+rail['x_end'])/2
    check('break-source-'+staff+'-common-rail',lambda im,r=rail,x=middle:cv2.line(im,(round(x-1.5*u),round(r['slope']*(x-1.5*u)+r['intercept'])),(round(x+1.5*u),round(r['slope']*(x+1.5*u)+r['intercept'])),255,round(.9*u)),False)
for j,head in enumerate(next(a['heads']for a in p['attacks']if len(a['heads'])>1)):
    check('erase-real-chord-member-'+str(j),lambda im,h=head:headbox(im,h['head_id']),False)
for rest in [a for a in p['attacks']if a.get('rest')]:
    def erase(im,rest=rest):
        x,y,w,h=rest['proof']['box'];cv2.rectangle(im,(x-2,y-2),(x+w+2,y+h+2),255,-1)
    check('erase-source-'+rest['type']+'-rest',erase,False)
normalflag=next(a['flag']for a in p['attacks']if 'flag'in a)
def erase_flag(im):
    x,y,w,h=normalflag['actual_flag_box'];cv2.rectangle(im,(x-1,y-1),(x+w+1,y+h+1),255,-1)
check('erase-independent-eighth-flag',erase_flag,False)
h=seg['heads'][recovered['head_id']]
check('insert-accidental-ink-before-missing-head',lambda im:cv2.line(im,(round(h['center'][0]-.7*u),round(h['center'][1]-.9*u)),(round(h['center'][0]-.7*u),round(h['center'][1]+.9*u)),0,4),False)
dotted=next(a for a in p['attacks']if a['dots']);dot=dotted['heads'][0]['dot_boxes'][0]
check('erase-source-dot',lambda im:cv2.rectangle(im,(dot[0]-1,dot[1]-1),(dot[0]+dot[2]+1,dot[1]+dot[3]+1),255,-1),False)
check('erase-empty-margin',lambda im:cv2.rectangle(im,(25,25),(55,55),255,-1),True)
# The source slash is tested separately from the rhythm: erasing only its
# off-stem arms must withdraw the slash flag, not force a guessed ornament.
grace=p['graces'][0];ss=grace['actual_stem'];line=grace['actual_slash']['slash'];im=g.copy()
for side in [-1,1]:
    x1=ss['x']+side*.22*u;x2=ss['x']+side*.9*u;y1=line['slope']*x1+line['intercept'];y2=line['slope']*x2+line['intercept'];cv2.line(im,(round(x1),round(y1)),(round(x2),round(y2)),255,5)
cv2.imwrite(str(OUT/'erase-slash-arms.png'),im);rows.append({'name':'erased-source-slash-with-stem-retained','pass':slash(im,grace['small_head'],ss,u)is None})
dx,dy=37,23;file=OUT/'translated.png';cv2.imwrite(str(file),cv2.copyMakeBorder(g,dy,0,dx,0,cv2.BORDER_CONSTANT,value=255));seg1,beams,spans,tokens=copy.deepcopy((s,b,sp,tt))
for st in seg1['staffs']:
    for point in st['points']:point['source_lines']=[[x+dx,y+dy]for x,y in point['source_lines']]
for h in seg1['heads']:h['center']=[h['center'][0]+dx,h['center'][1]+dy]
for voice in tokens:
    for t in voice:
        if t.get('image_coordinates')is not None:t['image_coordinates']=[t['image_coordinates'][0]+dx,t['image_coordinates'][1]+dy]
for beam in beams['beams']:
    beam['x_start']+=dx;beam['x_end']+=dx;beam['intercept']+=dy-beam['slope']*dx
    for a in beam['attacks']:
        a['stem_x']+=dx
        for h in a['heads']:h['head_center']=[h['head_center'][0]+dx,h['head_center'][1]+dy];h['stem_x']+=dx;h['beam_y']+=dy
for span in spans:span['x_start']+=dx;span['x_end']+=dx;span['intercept']+=dy-span['slope']*dx
tp=OUT/'translated-tokens.json';tp.write_text(json.dumps(tokens));q=plan(file,C/'source.musicxml',tp,seg1,beams,spans,model)
def signature(plan):
    return [{'measure':pr['measure'],'attacks':[{k:a[k]for k in ['staff','voice','type','dots','onset','duration','ratio']}|{'pitches':sorted(h['pitch']for h in a['heads'])}for a in pr['attacks']],'recovered_pitches':[h['pitch']for h in pr['recovered_heads']]}for pr in plan['proposals']]
rows.append({'name':'full-image-all-geometry-translation','pass':signature(base)==signature(q)})
candidate=ROOT/'round26/entrypoints/new-page-on/page-04/source.candidate.musicxml';apply(json.loads(json.dumps(base)),candidate,OUT/'replayed.musicxml');rows.append({'name':'serialized-plan-replay','pass':(OUT/'replayed.musicxml').read_bytes()==(ROOT/'round27/clock-v1/candidate.musicxml').read_bytes()})
apply(base,ROOT/'round27/clock-v1/candidate.musicxml',OUT/'already-correct.musicxml');rows.append({'name':'already-correct-candidate-preserved','pass':(OUT/'already-correct.musicxml').read_bytes()==(ROOT/'round27/clock-v1/candidate.musicxml').read_bytes()})
root=ET.parse(candidate).getroot();node=root.find('part/measure/note/pitch/octave');node.text='6';file=OUT/'prior-pitch-edit.musicxml';ET.ElementTree(root).write(file,encoding='utf-8',xml_declaration=True);audit=apply(base,file,OUT/'pitch-preserved.musicxml');rows.append({'name':'prior-candidate-pitch-change-preserved','pass':not audit['changes']and file.read_bytes()==(OUT/'pitch-preserved.musicxml').read_bytes()})
result={'tests':rows,'passed':sum(r['pass']for r in rows),'total':len(rows),'all_passed':all(r['pass']for r in rows),'reference_used':False};(OUT/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));assert result['all_passed']
