import argparse,json,sys,time
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round56'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_body_clock import plan
ap=argparse.ArgumentParser();ap.add_argument('--shard',type=int,required=True);ap.add_argument('--version',default='v2');a=ap.parse_args();OUT=ROOT/f'round56/source-controls-{a.shard}-{a.version}';OUT.mkdir(exist_ok=False);base=json.loads((ROOT/'round56/page1-clock-plan-v5.json').read_text());g=cv2.imread(base['inference_inputs']['image'],0);records=[];cases=[]
def erase(box):
    im=g.copy();x,y,w,h=map(round,box);im[y:y+h,x:x+w]=255;return im
for p in base['proposals']:
    mi=p['measure'];u=p['unit'];missing=next(r for r in p['source_rows']if r['ordinal']is None);whole=next(r for r in p['source_rows']if r['id']==missing['owned_whole_partner']);cases.append((f'm{mi}_actual',g,mi,True))
    for kind,r in [('filled',missing),('whole',whole)]:x,y=r['head']['center'];cases.append((f'm{mi}_erase_{kind}',erase([x-.7*u,y-.55*u,1.4*u,1.1*u]),mi,False))
    r=next(r for r in p['source_rows']if r['staff']=='1'and r['value']['dots']);cases.append((f'm{mi}_erase_dot',erase(r['source_dots'][0]),mi,False));cases.append((f'm{mi}_erase_clef',erase(p['source_keys'][1]['source_clef']['box']),mi,False));cases.append((f'm{mi}_erase_key',erase(p['source_keys'][1]['source_glyphs'][0]['box']),mi,False))
    ss=missing['value']['stem'];cy=(ss['head_y']+ss['free_y'])/2;cases.append((f'm{mi}_break_missing_stem',erase([ss['x']-.2*u,cy-.45*u,.4*u,.9*u]),mi,False))
    rail=p['source_rails'][-1]['actual_rail'];x=(rail['x_start']+rail['x_end'])/2;y=rail['slope']*x+rail['intercept'];cases.append((f'm{mi}_break_rail',erase([x-.2*u,y-.55*u,.4*u,1.1*u]),mi,False))
    group=p['source_full_beam_groups'][0]['source_rail_group'];x=(group['x_start']+group['x_end'])/2;y=group['slope']*x+group['intercept'];im=Image.fromarray(g);font=ImageFont.truetype(str(ROOT/'accidental-cnn/fonts/Bravura.otf'),round(2*u));ch=chr(0xe883);box=font.getbbox(ch,anchor='ls');ImageDraw.Draw(im).text((x-(box[0]+box[2])/2,y-1.3*u-(box[1]+box[3])/2),ch,font=font,fill=0,anchor='ls');cases.append((f'm{mi}_printed_tuplet',np.array(im),mi,False))
    rest=next(a for s in p['source_streams']for a in s['attacks']if a['rest']);cases.append((f'm{mi}_erase_rest',erase(rest['proof']['proof']['box']),mi,False))
for name,image,mi,expected in cases[a.shard::2]:
    path=OUT/(name+'.png');cv2.imwrite(str(path),image);args={k:Path(v)for k,v in base['inference_inputs'].items()};args['image']=path;start=time.time();result=plan(**args,candidate=Path(base['candidate']));found=[q for q in result['proposals']if q['measure']==mi];passed=bool(found)==expected;row={'name':name,'passed':passed,'proposed':[q['measure']for q in result['proposals']],'seconds':round(time.time()-start,2),'review':result['review']};records.append(row);(OUT/(name+'.json')).write_text(json.dumps(result,indent=2));(OUT/'progress.json').write_text(json.dumps(records,indent=2));print(json.dumps(row),flush=True);assert passed,name
(OUT/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'total':len(records),'records':records},indent=2))
