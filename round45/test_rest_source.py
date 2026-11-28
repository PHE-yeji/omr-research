import argparse,copy,json,sys,cv2,numpy as np
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];ap=argparse.ArgumentParser();ap.add_argument('--page',type=int,required=True);args=ap.parse_args();OUT=ROOT/f'round45/source-controls-v3-page{args.page}';OUT.mkdir(exist_ok=False)
sys.path[:0]=[str(ROOT/'round45'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_rest_clock import plan
load=lambda p:json.loads(Path(p).read_text());base=load(ROOT/f'round45/rest-clock-page{args.page}-v2-plan.json');proposal=base['proposals'][0];mi=proposal['measure'];case=ROOT/f'round44/entrypoint-final/baseline/page-{args.page:02}';folder=ROOT/f'round44/entrypoint-final/page-{args.page:02}';seg=load(folder/'augmented-segmentation.json');u=load(folder/'beam-graph.json')['unit'];g=cv2.imread(str(case/'source.png'),0);records=[]
def run(name,image,expected):
    path=OUT/(name+'.png');cv2.imwrite(str(path),image);result=plan(path,case/'source.musicxml',case/'tokens.json',seg,u,Path(base['candidate']));targets=[p for p in result['proposals']if p['measure']==mi];passed=bool(targets)==expected
    (OUT/(name+'.json')).write_text(json.dumps(result,indent=2));records.append({'name':name,'passed':passed,'target_proposed':bool(targets),'review':result['review']});(OUT/'progress.json').write_text(json.dumps(records,indent=2));print(json.dumps(records[-1]),flush=True);assert passed,name
run('actual_unchanged_source',g,True)
if args.page==1:
    point=proposal['omitted_model_rests'][0]['point'];font=ImageFont.truetype(str(ROOT/'round45/fonts/MScore.otf'),round(4*u))
    for name,code in [('quarter',0xe4e5),('quarter_z',0xe4f6),('16th',0xe4e7)]:
        im=Image.fromarray(g);box=font.getbbox(chr(code),anchor='ls');cx,cy=point[0]+.6*u,point[1]-u;ImageDraw.Draw(im).text((cx-(box[0]+box[2])/2,cy-(box[1]+box[3])/2),chr(code),font=font,fill=0,anchor='ls');run('insert_actual_'+name,np.asarray(im),False)
else:
    for r in proposal['source_rests']:
        image=g.copy();x,y,w,h=r['proof']['box'];image[y:y+h,x:x+w]=255;run('erase_actual_'+r['type'],image,False)
    r=next(r for r in proposal['source_rests']if r['type']=='quarter');image=g.copy();x,y,w,h=r['proof']['box'];cv2.circle(image,(round(x+w+.6*u),round(y+h/2)),round(.15*u),0,-1);run('actual_quarter_with_uncertain_dot',image,False)
(OUT/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'records':records},indent=2))
