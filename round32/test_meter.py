import argparse,copy,hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'round32'))
from multi_meter_glyphs import detect
from multi_meter_context import match_start_token,run,validate_sources
from PIL import Image,ImageDraw,ImageFont
import cv2,numpy as np
ap=argparse.ArgumentParser();ap.add_argument('--out',default='controls-final');args=ap.parse_args();OUT=ROOT/'round32'/args.out;OUT.mkdir(exist_ok=True);load=lambda p:json.loads(p.read_text());CASE=ROOT/'round32/full-before-meter-fix/baseline/page-01';gray=cv2.imread(str(CASE/'source.png'),0);seg=load(CASE/'segmentation.json');base=detect(gray,seg);starts=base['accepted'];token=next(t for voice in load(CASE/'tokens.json')for t in voice if t['rhythm'].startswith('timeSignature'));rows=[]
def record(name,passed,details=None):
    row={'name':name,'passed':bool(passed),'details':details};rows.append(row);(OUT/'progress.json').write_text(json.dumps(rows,indent=2));print(json.dumps(row),flush=True)
record('actual_two_staff12_over8',len(starts)==2 and all((r['numerator'],r['denominator'])==(12,8)for r in starts))
record('global_attention_between_two_actual_signatures',match_start_token(token,starts)['basis']=='two_independent_agreeing_printed_staff_signatures_at_same_column')
for name,which in [('erase-top-numerator',[(0,'upper')]),('erase-top-denominator',[(0,'lower')]),('erase-both-numerators',[(0,'upper'),(1,'upper')])]:
    g=gray.copy()
    for index,half in which:
        x,y,w,h=starts[index][half]['box'];g[y-2:y+h+2,x-2:x+w+2]=255
    p=detect(g,seg);cv2.imwrite(str(OUT/(name+'.png')),g);record(name,match_start_token(token,p['accepted'])is None and bool(p['review']),{'accepted':[(r['staff_index'],r['numerator'],r['denominator'])for r in p['accepted']],'reviews':len(p['review'])})
g=gray.copy();x,y,w,h=starts[0]['upper']['box'];g[y-2:y+h+2,x-2:x+round(.42*w)]=255;p=detect(g,seg);record('erase-only-leading-numerator-digit',not any(r['staff_index']==0 and r['numerator']==12 for r in p['accepted'])and match_start_token(token,p['accepted'])is None)
bad=copy.deepcopy(starts);bad[1]['numerator']=18;record('two_staff_disagreement',match_start_token(token,bad)is None)
bad=copy.deepcopy(starts);bad[1]['x']+=3*bad[1]['unit'];record('different_source_columns',match_start_token(token,bad)is None)
bad=copy.deepcopy(token);bad['image_coordinates'][0]+=20*starts[0]['unit'];record('unmatched_model_column',match_start_token(bad,starts)is None)
bad=copy.deepcopy(token);bad['image_coordinates'][1]=starts[0]['upper']['center'][1]-8*starts[0]['unit'];record('outside_both_printed_staff_ranges',match_start_token(bad,starts)is None)
last=ROOT/'round32/full-before-meter-fix/baseline/page-05';p=detect(cv2.imread(str(last/'source.png'),0),load(last/'segmentation.json'));record('final_thick_barlines_not_numeric1',not p['accepted']and not p['review']and len(p['discarded_barline_fragments'])==2)

def synthetic(n,d,fontname):
    u=20;im=Image.new('L',(340,220),255);font=ImageFont.truetype(str(ROOT/'accidental-cnn/fonts'/fontname),120)
    for value,cy in [(n,80),(d,120)]:
        text=''.join(chr(0xe080+int(c))for c in str(value));box=font.getbbox(text);glyph=Image.new('L',(350,160),255);ImageDraw.Draw(glyph).text((10-box[0],10-box[1]),text,font=font,fill=0);glyph=glyph.crop(glyph.point(lambda v:255-v).getbbox());h=40;w=round(glyph.width*h/glyph.height);glyph=glyph.resize((w,h),Image.Resampling.LANCZOS);im.paste(glyph,(140-w//2,cy-h//2))
    draw=ImageDraw.Draw(im)
    for yy in [60,80,100,120,140]:draw.line((20,yy,320,yy),fill=0,width=1)
    staff={'points':[{'source_lines':[[x,yy]for yy in [60,80,100,120,140]]}for x in [20,320]]};return np.asarray(im),{'staffs':[staff],'heads':[]}
matrix=[]
for fontname in ['Bravura.otf','Leland.otf']:
    for n,d in [(1,8),(3,4),(4,4),(6,8),(9,8),(10,8),(11,8),(12,8),(16,16),(24,16),(32,32),(64,64)]:
        image,s=synthetic(n,d,fontname);p=detect(image,s);actual=[(r['numerator'],r['denominator'])for r in p['accepted']];passed=actual==[(n,d)];matrix.append({'font':fontname,'expected':[n,d],'actual':actual,'passed':passed});cv2.imwrite(str(OUT/f'{fontname}-{n}-{d}.png'),image)
record('generic_font_numeric_word_matrix',all(r['passed']for r in matrix),matrix)
for n,d in [(111,8),(12,3),(0,8)]:
    image,s=synthetic(n,d,'Bravura.otf');p=detect(image,s);record(f'unsupported_meter_{n}_{d}',not p['accepted'],{'accepted':[(r['numerator'],r['denominator'])for r in p['accepted']],'reviews':len(p['review'])})
pages=load(ROOT/'round32/context-pages.json');verified=validate_sources(pages);record('all5_source_pages_bound_to_original_pdf',verified['page_count']==5)
for name,alter in [('missing_document_page',lambda p:p[:-1]),('out_of_order_document',lambda p:[p[1],p[0]]+p[2:])]:
    rejected=False
    try:validate_sources(alter(copy.deepcopy(pages)))
    except AssertionError:rejected=True
    record(name,rejected)
path=Path(pages[-1]['candidate']);tree=ET.parse(path);time=tree.find('part/measure/attributes/time');time.find('beats').text='5';time.find('beat-type').text='4';conflict=OUT/'conflicting-length.musicxml';tree.write(conflict,encoding='utf-8');pp=copy.deepcopy(pages);pp[-1]['candidate']=str(conflict);rr=run(pp,OUT/'length-conflict');last=rr['pages'][-1];record('different_bar_length_not_overwritten',ET.parse(last['candidate']).findtext('part/measure/attributes/time/beats')=='5'and 'different_meter_length_requires_rhythm_reconstruction'in last['review'])
tree=ET.parse(path);time=tree.find('part/measure/attributes/time');time[:]=[];ET.SubElement(time,'senza-misura');free=OUT/'free.musicxml';tree.write(free,encoding='utf-8');pp=copy.deepcopy(pages);pp[-1]['candidate']=str(free);rr=run(pp,OUT/'free-preserved');record('actual_free_marker_preserved',ET.parse(rr['pages'][-1]['candidate']).find('part/measure/attributes/time/senza-misura')is not None)
result={'passed':sum(r['passed']for r in rows),'total':len(rows),'all_passed':all(r['passed']for r in rows),'rows':rows};(OUT/'results.json').write_text(json.dumps(result,indent=2));assert result['all_passed']
