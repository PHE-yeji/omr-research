"""Whole-plan tests rebind deliberately edited source-page test copies."""
import copy,json,sys,time
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round54'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_document_ties import plan,sha
OUT=ROOT/'round54/document-source-controls-v3';OUT.mkdir(exist_ok=False);base=json.loads((ROOT/'round54/document-tie-plan-v4.json').read_text());p=base['proposals'][0];records=[];cases=[]
for side in ['start','stop']:
    endpoint=p[side];arc=endpoint['source_arc'];row=base['pages'][endpoint['page']-1];case=Path(row['case']);g=cv2.imread(str(case/'source.png'),0);u=arc['unit'];hx,hy=endpoint['assignment']['head']['center']
    for action in ['erase_arc','erase_head','erase_header_clef','erase_header_key']+(['inject_prior_same_pitch_sharp']if side=='start'else[]):
        im=g.copy()
        if action=='erase_arc':
            for x,y,w in arc['pixel_profile']:
                cy=round(hy+arc['side']*y);im[cy-round(w/2)-1:cy+round(w/2)+2,round(x)]=255
        elif action=='erase_head':im[round(hy-.7*u):round(hy+.7*u),round(hx-.9*u):round(hx+.9*u)]=255
        elif action=='inject_prior_same_pitch_sharp':
            from PIL import Image,ImageDraw,ImageFont
            prior=endpoint['source_prior_same_pitch_sign_proofs'][0]['assignment']['head'];px,py=prior['center'];font=ImageFont.truetype(str(ROOT/'accidental-cnn/fonts/Bravura.otf'),round(4*u));ch=chr(0xe262);box=font.getbbox(ch,anchor='ls');pil=Image.fromarray(im);ImageDraw.Draw(pil).text((px-.8*u-box[2],py),ch,font=font,fill=0,anchor='ls');im=__import__('numpy').array(pil)
        else:
            x,y,w,h=endpoint['independent_source_clef']['box']if action=='erase_header_clef'else endpoint['source_key']['source_glyphs'][0]['box'];im[y:y+h,x:x+w]=255
        cases.append((side+'_'+action,side,im))
for name,side,image in cases:
    page=p[side]['page'];pages=copy.deepcopy(base['pages']);original=Path(pages[page-1]['case']);folder=OUT/name;case=folder/f'page-{page:02}';case.mkdir(parents=True)
    for filename in ['source.musicxml','tokens.json','segmentation.json']:(case/filename).write_bytes((original/filename).read_bytes())
    cv2.imwrite(str(case/'source.png'),image);manifest=json.loads((original.parent/'manifest.json').read_text());record=next(r for r in manifest['pages']if r['page']==page);record['directory']=str(case.resolve());record['source_image_sha256']=sha(case/'source.png');(folder/'manifest.json').write_text(json.dumps(manifest,indent=2));pages[page-1]['case']=str(case.resolve());start=time.time();result=plan(pages,Path(base['candidate']));passed=not result['proposals'];row={'name':name,'passed':passed,'seconds':round(time.time()-start,2),'review':result['review']};records.append(row);(folder/'plan.json').write_text(json.dumps(result,indent=2));(OUT/'progress.json').write_text(json.dumps(records,indent=2));print(json.dumps(row),flush=True);assert passed,name
(OUT/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'total':len(records),'records':records},indent=2))


