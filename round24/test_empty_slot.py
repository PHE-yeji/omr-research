"""The new accidental-clearing branch requires actual clear paper evidence."""
import copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round24'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from beam_identity_pitch import plan
C=ROOT/'round20/first-inference/baseline/page-04';CACHE=ROOT/'round20/first-inference/page-04';OUT=ROOT/'round24/empty-slot-controls';OUT.mkdir(exist_ok=True);s=json.loads((CACHE/'augmented-segmentation.json').read_text());b=json.loads((CACHE/'beam-graph.json').read_text());sp=json.loads((CACHE/'source-events.json').read_text())['octave_spans'];base=json.loads((ROOT/'round24/pitch-v1/plan.json').read_text());p=next(v for v in base['proposals']if v['kind']=='source_empty_accidental_slot');ti=p['token_index'];u=b['unit'];gray=cv2.imread(str(C/'source.png'),0);model=ROOT/'accidental-cnn/experiment3/model.pt';rows=[]
def run(name,im,expected,primary=C/'source.musicxml'):
    file=OUT/(name+'.png');cv2.imwrite(str(file),im);q=plan(file,primary,C/'tokens.json',s,b,sp,model);actual=any(v['token_index']==ti for v in q['proposals']);row={'name':name,'expected':expected,'actual':actual,'pass':actual==expected};rows.append(row);print(json.dumps(row),flush=True)
run('unmodified-source',gray,True)
x,y=s['heads'][p['head_id']]['center'];box=p['empty_sign_evidence']['source_box'];xa,ya,w,h=box
for kind in['natural','sharp']:
    graph=json.loads((CACHE/'source-events.json').read_text());glyph=next(hh['visible_glyph_classifier']['isolated_source_shape']['glyph']for aa in graph['attacks']for hh in aa['heads']if hh.get('visible_glyph_classifier',{}).get('kind')==kind and hh.get('visible_glyph_classifier',{}).get('isolated_source_shape'));gx,gy,gw,gh=glyph['box'];patch=gray[gy:gy+gh,gx:gx+gw];xx=round(x-1.35*u);yy=round(y-(glyph['pitch_y']-gy));im=gray.copy();im[yy:yy+gh,xx:xx+gw]=np.minimum(im[yy:yy+gh,xx:xx+gw],patch);run('insert-real-'+kind,im,False)
im=gray.copy();cv2.line(im,(xa+round(.3*u),ya+round(.3*u)),(xa+round(.3*u),ya+h-round(.3*u)),0,2);run('insert-unexplained-vertical-ink',im,False)
root=ET.parse(C/'source.musicxml').getroot();from score_mapping import read_notes
n=read_notes(root)[p['note_ordinal']]['node'];ET.SubElement(n,'tie',type='stop');primary=OUT/'tied-carry.musicxml';ET.ElementTree(root).write(primary,encoding='utf-8',xml_declaration=True);run('tied-accidental-carry-is-not-cleared',gray,False,primary)
for i,sy in enumerate(p['empty_sign_evidence']['source_staff_rows_removed']):
    im=gray.copy();yy=round(sy);im[yy-3:yy+4,round(x-5*u):round(x+5*u)]=255;run('erase-proved-staff-row-'+str(i),im,False)
im=gray.copy();im[:20,:20]=255;run('erase-empty-margin',im,True)
result={'tests':rows,'passed':sum(r['pass']for r in rows),'total':len(rows),'all_passed':all(r['pass']for r in rows),'reference_used':False};(OUT/'results.json').write_text(json.dumps(result,indent=2));assert result['all_passed']
