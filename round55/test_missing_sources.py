import argparse,copy,json,sys,time
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round55'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_missing_body import plan
ap=argparse.ArgumentParser();ap.add_argument('--shard',type=int,required=True);a=ap.parse_args();OUT=ROOT/f'round55/source-controls-{a.shard}';OUT.mkdir(exist_ok=False);base=json.loads((ROOT/'round55/page2-missing-plan-v6.json').read_text());p=base['proposals'][0];r=next(r for r in p['source_rows']if r['id']in p['missing_ids']);u=p['unit'];g=cv2.imread(base['inference_inputs']['image'],0);cases=[]
def erase(box):
    im=g.copy();x,y,w,h=map(round,box);im[y:y+h,x:x+w]=255;return im
def glyph(code,x,y,size):
    im=Image.fromarray(g);font=ImageFont.truetype(str(ROOT/'accidental-cnn/fonts/Bravura.otf'),round(size*u));ch=chr(code);box=font.getbbox(ch,anchor='ls');ImageDraw.Draw(im).text((x-(box[0]+box[2])/2,y-(box[1]+box[3])/2),ch,font=font,fill=0,anchor='ls');return np.array(im)
cases.append(('actual_positive',g,True))
for label,head in [('missing_filled_body',r['head']),('existing_whole_body',next(q['head']for q in p['source_rows']if q['id']==r['owned_whole_partner']))]:
    x,y=head['center'];cases.append(('erase_'+label,erase([x-.7*u,y-.55*u,1.4*u,1.1*u]),False))
ss=r['value']['stem'];y=(ss['head_y']+ss['free_y'])/2;cases.append(('break_actual_filled_stem',erase([ss['x']-.22*u,y-.5*u,.44*u,u]),False))
for staff in ['1','2']:
    attack=next(a for s in p['source_streams']if s['staff']==staff for a in s['attacks']if len(a['heads'])>1);member=next(q for q in p['source_rows']if q['id']==attack['heads'][0]);ss=member['value']['stem'];y=(ss['head_y']+ss['free_y'])/2;cases.append(('break_staff'+staff+'_chord_stem',erase([ss['x']-.22*u,y-.5*u,.44*u,u]),False))
d=next(q['source_dots'][0]for q in p['source_rows']if q['source_dots']);cases.append(('erase_actual_dot',erase(d),False))
rest=next(a for s in p['source_streams']for a in s['attacks']if a['rest']);cases.append(('erase_existing_rest',erase(rest['proof']['proof']['box']),False))
cases.append(('erase_header_clef',erase(p['source_keys'][1]['source_clef']['box']),False));cases.append(('erase_header_key',erase(p['source_keys'][1]['source_glyphs'][0]['box']),False))
line=p['source_full_beam_groups'][0]['source_rail_group'];x=(line['x_start']+line['x_end'])/2;y=line['slope']*x+line['intercept'];cases.append(('insert_printed_triplet',glyph(0xe883,x,y-1.3*u,2),False));cases.append(('insert_extra_rest',glyph(0xe4e5,950,665,4),False));hx,hy=r['head']['center'];cases.append(('insert_source_sharp',glyph(0xe262,hx-1.05*u,hy,4),False))
records=[]
for name,image,expected in cases[a.shard::2]:
    path=OUT/(name+'.png');cv2.imwrite(str(path),image);args={k:Path(v)for k,v in base['inference_inputs'].items()};args['image']=path;start=time.time();result=plan(**args,candidate=Path(base['candidate']));passed=bool(result['proposals'])==expected;row={'name':name,'passed':passed,'proposals':len(result['proposals']),'seconds':round(time.time()-start,2),'review':result['review']};records.append(row);(OUT/(name+'.json')).write_text(json.dumps(result,indent=2));(OUT/'progress.json').write_text(json.dumps(records,indent=2));print(json.dumps(row),flush=True);assert passed,name
(OUT/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'total':len(records),'records':records},indent=2))

