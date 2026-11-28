import argparse,json,sys,time
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round58'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_multirole_clock import plan
ap=argparse.ArgumentParser();ap.add_argument('--shard',type=int,required=True);ap.add_argument('--version',default='v3');a=ap.parse_args();OUT=ROOT/f'round58/source-controls-{a.shard}-{a.version}';OUT.mkdir(exist_ok=False);b=json.loads((ROOT/'round58/page1-role-plan-v17.json').read_text());g=cv2.imread(b['inference_inputs']['image'],0);records=[];cases=[]
def erase(box):
    im=g.copy();x,y,w,h=map(round,box);im[y:y+h,x:x+w]=255;return im
for q in b['proposals']:
    mi=q['measure'];u=q['unit'];cases.append((f'm{mi}_actual',g,mi,True));missing=[r for r in q['source_rows']if r['ordinal']is None]
    for r in missing:
        x,y=r['head']['center'];cases.append((f'm{mi}_erase_{r["id"]}',erase([x-.6*u,y-.45*u,1.2*u,.9*u]),mi,False));s=r['value']['stem'];cy=s['head_y']+(-u if s['direction']=='up'else u);cases.append((f'm{mi}_break_{r["id"]}_stem',erase([s['x']-.2*u,cy-.25*u,.4*u,.5*u]),mi,False))
    for k,pair in enumerate(q['source_mixed_body_proofs']):
        for body in pair['proof']['bodies']:
            x,y=body['head']['center'];cases.append((f'm{mi}_erase_pair{k}_{body["kind"]}',erase([x-.6*u,y-.45*u,1.2*u,.9*u]),mi,False))
    cross=next(r for r in q['source_rails']if len(set(r['physical_staff_indices']))>1);rail=cross['actual_rail'];x=(rail['x_start']+rail['x_end'])/2;y=rail['slope']*x+rail['intercept'];cases.append((f'm{mi}_break_cross_rail',erase([x-.2*u,y-.5*u,.4*u,u]),mi,False))
    for side in ['up','down']:
        font=ImageFont.truetype(str(ROOT/'accidental-cnn/fonts/Bravura.otf'),round(2*u));ch=chr(0xe883);box=font.getbbox(ch,anchor='ls');im=Image.fromarray(g);yy=y+(-1.3*u if side=='up'else 1.3*u);ImageDraw.Draw(im).text((x-(box[0]+box[2])/2,yy-(box[1]+box[3])/2),ch,font=font,fill=0,anchor='ls');cases.append((f'm{mi}_printed3_{side}',np.array(im),mi,False))
    rest=next(a for s in q['source_streams']for a in s['attacks']if a['rest']);cases.append((f'm{mi}_erase_rest',erase(rest['binding']['proof']['box']),mi,False))
    flagged=next(r for r in q['source_rows']if r['value'].get('flag'));s=flagged['value']['stem'];up=s['direction']=='up';fy=s['free_y'];cases.append((f'm{mi}_erase_flag',erase([s['x']+.2*u,fy-.4*u if up else fy-2*u,1.3*u,2.4*u]),mi,False))
for name,image,mi,expected in cases[a.shard::2]:
    path=OUT/(name+'.png');cv2.imwrite(str(path),image);args={k:Path(v)for k,v in b['inference_inputs'].items()};args['image']=path;t=time.time();p=plan(**args,candidate=Path(b['candidate']));found=any(q['measure']==mi for q in p['proposals']);row={'name':name,'passed':found==expected,'proposals':[q['measure']for q in p['proposals']],'seconds':round(time.time()-t,2)};records.append(row);(OUT/(name+'.json')).write_text(json.dumps(p,indent=2));(OUT/'progress.json').write_text(json.dumps(records,indent=2));print(json.dumps(row),flush=True);assert row['passed'],name
(OUT/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'records':records},indent=2))
