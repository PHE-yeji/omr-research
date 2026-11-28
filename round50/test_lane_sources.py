import copy,json,sys,cv2,numpy as np
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round50/source-controls-v2';OUT.mkdir(exist_ok=False);sys.path[:0]=[str(ROOT/'round50'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_complete_lane import plan
load=lambda p:json.loads(Path(p).read_text());base=load(ROOT/'round50/lane-v4-plan.json');p=base['proposals'][0];g=cv2.imread(base['source_inputs'][0]['path'],0);case=ROOT/'round48/actual-page1-development/baseline/page-01';folder=ROOT/'round48/entrypoint-page1-development/page-01';seg=load(folder/'augmented-segmentation.json');u=load(folder/'beam-graph.json')['unit'];records=[]
def test(name,image,expected):
    path=OUT/(name+'.png');cv2.imwrite(str(path),image);result=plan(path,case/'source.musicxml',case/'tokens.json',seg,u,Path(base['candidate']));found=[q for q in result['proposals']if(q['measure'],q['voice'])==(p['measure'],p['voice'])];passed=bool(found)==expected;records.append({'name':name,'passed':passed,'proposed':bool(found),'review':result['review']});(OUT/(name+'.json')).write_text(json.dumps(result,indent=2));(OUT/'progress.json').write_text(json.dumps(records,indent=2));print(json.dumps(records[-1]),flush=True);assert passed,name
test('actual_complete_lane',g,True)
r=next(r for r in p['rows']if r['value'].get('flag'));x,y,w,h=r['value']['flag']['source_box'];image=g.copy();image[y:y+h,x:x+w]=255;test('erase_actual_attached_flag',image,False)
line=p['source_beams'][0]['stack']['actual_rails'][0];image=g.copy();x=round((line['x_start']+line['x_end'])/2);y=round(line['slope']*x+line['intercept']);image[y-round(.45*u):y+round(.45*u),x-5:x+5]=255;test('break_actual_primary_rail',image,False)
r=p['rows'][0];image=g.copy();x,y=r['head']['center'];image[round(y-.7*u):round(y+.7*u),round(x-.8*u):round(x+.8*u)]=255;test('erase_actual_lane_head',image,False)
line=p['source_full_beam_groups'][0]['source_rail_group'];cx=(line['x_start']+line['x_end'])/2;cy=line['slope']*cx+line['intercept'];image=Image.fromarray(g);font=ImageFont.truetype(str(ROOT/'accidental-cnn/fonts/Bravura.otf'),round(2*u));ch=chr(0xe883);box=font.getbbox(ch,anchor='ls');ImageDraw.Draw(image).text((cx-(box[0]+box[2])/2,cy-1.3*u-(box[1]+box[3])/2),ch,font=font,fill=0,anchor='ls');test('insert_real_printed_triplet_digit',np.asarray(image),False)
result={'passed':len(records),'total':len(records),'all_passed':True,'records':records};(OUT/'results.json').write_text(json.dumps(result,indent=2))
