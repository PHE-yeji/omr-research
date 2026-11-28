"""Check actual source fingering versus previously source-checked double sharp."""
import copy,json,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round17'),str(ROOT/'rhythm')]
from fingering_probe import read
out=ROOT/'round17/fingering-controls';out.mkdir(exist_ok=True);results=[]
def record(name,expected,actual):
    r={'name':name,'expected':expected,'actual':actual,'pass':expected==actual};results.append(r);print(json.dumps(r))
g=json.loads((ROOT/'round17/op27-page05-v2/page-05/source-events.json').read_text());im=cv2.imread(g['source'],0);h=next(h for a in g['attacks']for h in a['heads']if h['head_id']==266);u=json.loads((ROOT/'round17/op27-page05-v2/page-05/beam-graph.json').read_text())['unit']
r=read(im,h['center'],u,None);digits=[p for p in r if p['accepted']];record('actual-fingering-read-independently',['2'],[p['fingering']['digit']for p in digits])
p=digits[0];x,y,w,height=p['glyph']['box'];erased=im.copy();cv2.rectangle(erased,(x-1,y-1),(x+w+1,y+height+1),255,-1);cv2.imwrite(str(out/'erased-finger.png'),erased)
record('erase-digit-removes-fingering-proof',[],[p['fingering']['digit']for p in read(erased,h['center'],u,None)if p['accepted']])
dx,dy=37,23;shift=cv2.copyMakeBorder(im,dy,0,dx,0,cv2.BORDER_CONSTANT,value=255)
record('translated-fingering-preserved',['2'],[p['fingering']['digit']for p in read(shift,[h['center'][0]+dx,h['center'][1]+dy],u,None)if p['accepted']])
old=json.loads((ROOT/'round15/prior-regression/rhapsody-p5/source-events.json').read_text());gray=cv2.imread(old['source'],0);beams=json.loads((ROOT/'round14/fresh-rhapsody-p5-fixed/beam-graph.json').read_text());tested=[]
for a in old['attacks']:
    for head in a['heads']:
        if head['alter']!=2 or head.get('visible_glyph_classifier',{}).get('kind')!='double_sharp':continue
        rr=read(gray,head['center'],beams['unit'],None);tested.append({'head_id':head['head_id'],'actual_fingerings':[p['fingering']['digit']for p in rr if p['accepted']]})
record('previous-real-double-sharps-not-classified-as-fingering',True,bool(tested)and all(not t['actual_fingerings']for t in tested))
(out/'results.json').write_text(json.dumps({'results':results,'double_sharp_cases':tested,'all_pass':all(r['pass']for r in results)},indent=2))
