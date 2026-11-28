import argparse,copy,hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round31'))
from physical_roles import plan
from export_roles import apply,identity
from score_mapping import read_notes,align
import cv2
ap=argparse.ArgumentParser();ap.add_argument('--shard',type=int,required=True);args=ap.parse_args();OUT=ROOT/f'round31/controls-{args.shard}';OUT.mkdir(exist_ok=True);load=lambda p:json.loads(p.read_text());RUN=ROOT/'round29/unseen-op55no2/first-inference';CASE=RUN/'baseline/page-05';FINAL=RUN/'page-05';candidate=ROOT/'round30/entrypoints/op55-on/page-05/source.candidate.musicxml';base=load(ROOT/'round31/physical-plan.json');seg=load(FINAL/'augmented-segmentation.json');beams=load(FINAL/'beam-graph.json');spans=load(FINAL/'source-events.json')['octave_spans'];image=cv2.imread(str(CASE/'source.png'),0);tests=['erase-first-quintuplet-digit','erase-held-stem','erase-left-rail','erase-recovered-head','erase-one-opposed-lobe','insert-mark-in-unknown-sign-slot','insert-real-head-in-claimed-empty-slot','stale-candidate','stale-image','protected-extra-expression','preserve-current-expression','repeat-serialized-plan'];results=[]
for name in tests[args.shard::2]:
    folder=OUT/name;folder.mkdir(exist_ok=True);gray=image.copy();p=copy.deepcopy(base);current=candidate;source=CASE/'source.png';target=2
    if name.startswith('erase-')or name.startswith('insert-'):
        pr=next(q for q in base['proposals']if q['measure']==2)
        if name=='erase-first-quintuplet-digit':
            g=next(g for g in pr['groups']if g['digit']);x,y,w,h=g['digit']['box'];gray[y-2:y+h+2,x-2:x+w+2]=255
        elif name=='erase-held-stem':
            r=next(r for g in pr['groups']if g.get('bare_source_role')for r in g['rows']);s=r['value']['stem'];x=round(s['x']);a,b=sorted([s['head_y'],s['free_y']]);gray[round(a+6):round(b-8),x-4:x+5]=255
        elif name=='erase-left-rail':
            g=next(g for g in pr['groups']if g['rows'][0]['staff']=='2');r=g['proof']['actual_rails'][0];a,b=round(r['x_start']+25),round(r['x_end']-25);cv2.line(gray,(a,round(r['slope']*a+r['intercept'])),(b,round(r['slope']*b+r['intercept'])),255,20)
        elif name=='erase-recovered-head':
            r=next(r for r in pr['source_notes']if r['ordinal']is None);cv2.ellipse(gray,tuple(round(v)for v in r['head']['center']),(17,11),0,0,360,255,-1)
        elif name=='erase-one-opposed-lobe':
            h=base['opposite_lobe_evidence'][0]['actual_lobes_and_opposite_stems'][0]['head'];cv2.ellipse(gray,tuple(round(v)for v in h['center']),(17,10),0,0,360,255,-1)
        elif name=='insert-mark-in-unknown-sign-slot':
            target=4;pr=next(q for q in base['proposals']if q['measure']==target);r=next(r for r in pr['source_notes']if r.get('missing_head_glyph',{}).get('kind')=='unknown');x,y,w,h=r['independent_empty_slot']['source_box'];cx=x+w//2;cy=y+h//2;cv2.line(gray,(cx-3,cy-16),(cx-3,cy+9),0,2);cv2.line(gray,(cx+3,cy-8),(cx+3,cy+17),0,2);cv2.line(gray,(cx-3,cy-1),(cx+3,cy-5),0,2);cv2.line(gray,(cx-3,cy+8),(cx+3,cy+4),0,2)
        else:
            proof=load(ROOT/'round31/export-audit.json')['changes'][0]['removed_empty_model_roles'][0]['source_absence_evidence'];xy=tuple(round(v)for v in proof['predicted_physical_pitch_center']);cv2.ellipse(gray,xy,(12,8),-12,0,360,0,-1)
        source=folder/'source.png';cv2.imwrite(str(source),gray);p=plan(source,CASE/'source.musicxml',CASE/'tokens.json',seg,beams,spans,ROOT/'accidental-cnn/experiment3/model.pt');p['source_candidate_sha256']=hashlib.sha256(current.read_bytes()).hexdigest()
    elif name in ['stale-candidate','protected-extra-expression','preserve-current-expression']:
        tree=ET.parse(current)
        if name=='stale-candidate':tree.find('part/measure/note/pitch/step').text='C'
        else:
            old,_=align(ET.parse(CASE/'source.musicxml').getroot(),load(CASE/'tokens.json'));nn=read_notes(tree.getroot());ordinal=36 if name=='protected-extra-expression'else 24;n=next(n for n in nn if identity(n)==identity(old[ordinal]));ns=n['node'].find('notations')
            if ns is None:ns=ET.SubElement(n['node'],'notations')
            ar=ET.SubElement(ns,'articulations');ET.SubElement(ar,'staccato'if name=='protected-extra-expression'else'tenuto')
        current=folder/'input.musicxml';tree.write(current,encoding='utf-8')
        if name!='stale-candidate':p['source_candidate_sha256']=hashlib.sha256(current.read_bytes()).hexdigest()
    elif name=='stale-image':
        source=folder/'source.png';gray[0:10,0:10]=0;cv2.imwrite(str(source),gray)
        # Bind path to changed bytes while retaining the original digest.
        p['source_inputs'][0]['path']=str(source)
    elif name=='repeat-serialized-plan':p=json.loads(json.dumps(base))
    output=folder/'candidate.musicxml';a=apply(p,current,source,CASE/'tokens.json',output);changed=[r['measure']for r in a['changes']]
    if name=='preserve-current-expression':passed=target in changed and ET.parse(output).find('.//tenuto')is not None
    elif name=='repeat-serialized-plan':passed=output.read_bytes()==(ROOT/'round31/op55-development.musicxml').read_bytes()and changed==[2,3,4]
    else:passed=target not in changed
    row={'name':name,'target_measure':target,'changed':changed,'passed':passed,'withheld':a['withheld'],'source_proposals':[q['measure']for q in p['proposals']]};results.append(row);(folder/'audit.json').write_text(json.dumps(row,indent=2));print(json.dumps({k:v for k,v in row.items()if k!='withheld'}),flush=True);(OUT/'results.json').write_text(json.dumps({'completed':len(results),'total':len(tests[args.shard::2]),'passed':sum(r['passed']for r in results),'all_passed':all(r['passed']for r in results),'rows':results},indent=2))
assert all(r['passed']for r in results)
