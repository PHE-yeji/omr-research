"""Geometry translation, source-lobe erasure, and pitch anti-hallucination."""
import copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round22'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from mixed_attack_clock import plan,apply
from chord_lobes import augment
from beam_identity_pitch import plan as pitch
C=ROOT/'round20/first-inference/baseline/page-04';CACHE=ROOT/'round20/first-inference/page-04';OUT=ROOT/'round22/invariance';OUT.mkdir(exist_ok=True);s=json.loads((ROOT/'round22/lobe-geometry/segmentation.json').read_text());b=json.loads((ROOT/'round22/lobe-geometry/beams.json').read_text());sp=json.loads((CACHE/'source-events.json').read_text())['octave_spans'];tt=json.loads((C/'tokens.json').read_text());model=ROOT/'accidental-cnn/experiment3/model.pt';gray=cv2.imread(str(C/'source.png'),0);u=b['unit'];rows=[]
base=plan(C/'source.png',C/'source.musicxml',C/'tokens.json',s,b,sp,model);assert len(base['proposals'])==1;mi=base['proposals'][0]['measure']
def signature(p):return [{'measure':pr['measure'],'units':[{'context':v['context'],'start':v['start'],'duration':v['duration'],'ratio':v['ratio'],'heads':[[{k:h[k]for k in['head_id','note_ordinal','pitch']}for h in a['heads']]for a in v['attacks']]}for v in pr['units']]}for pr in p['proposals']]
dx,dy=37,23;translated=cv2.copyMakeBorder(gray,dy,0,dx,0,cv2.BORDER_CONSTANT,value=255);file=OUT/'translated.png';cv2.imwrite(str(file),translated);seg,beams,spans,tokens=copy.deepcopy((s,b,sp,tt))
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
tp=OUT/'translated-tokens.json';tp.write_text(json.dumps(tokens));q=plan(file,C/'source.musicxml',tp,seg,beams,spans,model);rows.append({'name':'full-image-and-geometry-translation','pass':signature(base)==signature(q)})
loaded=json.loads(json.dumps(base));apply(loaded,ROOT/'round21/runner-page04-final/page-04/source.candidate.musicxml',OUT/'replayed.musicxml');rows.append({'name':'serialized-plan-replay','pass':(OUT/'replayed.musicxml').read_bytes()==(ROOT/'round22/clock-v1/candidate.musicxml').read_bytes()})
# Independent source lobe detection may not reuse a missing image core.
oldseg=json.loads((CACHE/'augmented-segmentation.json').read_text());p=augment(gray,oldseg,u);recovery=p['chord_lobe_recovery']['added_heads'];target=next(h for h in recovery if 2030<h['center'][0]<2055 and 1670<h['center'][1]<1690);x,y=target['center'];im=gray.copy();cv2.rectangle(im,(round(x-.8*u),round(y-.45*u)),(round(x+.8*u),round(y+.45*u)),255,-1);f=OUT/'erase-real-merged-lobe.png';cv2.imwrite(str(f),im);q=augment(im,oldseg,u);still=any(abs(h['center'][0]-x)<.4*u and abs(h['center'][1]-y)<.4*u for h in q['chord_lobe_recovery']['added_heads']);rows.append({'name':'erase-source-chord-lobe-with-stale-mask','pass':not still})
# The corrected high pitch must disappear after its real ledger ladder is
# erased even though the decoder attention and cached beam are unchanged.
pp=pitch(C/'source.png',C/'source.musicxml',C/'tokens.json',s,b,sp,model);assert len(pp['proposals'])>=3
edit=pp['proposals'][0];h=s['heads'][edit['head_id']];x,y=h['center'];im=gray.copy()
for rail in edit['geometry']['evidence']['ledger_strokes']:
    yy=round(rail['y']);im[yy-3:yy+4,round(x-.8*u):round(x+.8*u)]=255
f=OUT/'erase-high-ledgers.png';cv2.imwrite(str(f),im);q=pitch(f,C/'source.musicxml',C/'tokens.json',s,b,sp,model);rows.append({'name':'erase-high-ledger-anchors','pass':not any(r['token_index']==edit['token_index']for r in q['proposals'])})
# Reject a duplicated/unexplained baseline role, rather than silently deleting.
r=ET.parse(C/'source.musicxml').getroot();m=r.findall('part/measure')[mi-1];n=ET.SubElement(m,'note');ET.SubElement(n,'rest');ET.SubElement(n,'duration').text='1';ET.SubElement(n,'voice').text='9';ET.SubElement(n,'type').text='64th';ET.SubElement(n,'staff').text='1';f=OUT/'with-extra-rest.musicxml';ET.ElementTree(r).write(f,encoding='utf-8',xml_declaration=True);q=plan(C/'source.png',f,C/'tokens.json',s,b,sp,model);rows.append({'name':'source-rest-role-prevents-replacement','pass':not any(pr['measure']==mi for pr in q['proposals'])})
result={'tests':rows,'passed':sum(r['pass']for r in rows),'total':len(rows),'all_passed':all(r['pass']for r in rows)};(OUT/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));assert result['all_passed']
