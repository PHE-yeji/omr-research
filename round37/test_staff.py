import copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round37/controls';OUT.mkdir(exist_ok=True);sys.path[:0]=[str(ROOT/'round37'),str(ROOT/'round34'),str(ROOT/'round9')]
from source_physical_staff import plan,apply
from source_clef_context import read as read_clef,at as clef_at
from evaluation_helpers import native
from run_checks import schema
from lxml import etree
run=ROOT/'round36/entrypoint-final';case=run/'baseline/page-04';folder=run/'page-04';image=case/'source.png';primary=case/'source.musicxml';tokens=case/'tokens.json';gray=cv2.imread(str(image),0);seg=json.loads((folder/'augmented-segmentation.json').read_text());unit=json.loads((folder/'beam-graph.json').read_text())['unit'];base=json.loads((ROOT/'round37/physical-staff-plan.json').read_text());assert len(base['proposals'])==1;p=base['proposals'][0];rows=[{'name':'actual_physical_staff_unique_source_proof','passed':True}]
variations={};g=gray.copy();x,y=p['actual_head']['center'];g[round(y-.65*unit):round(y+.65*unit),round(x-.9*unit):round(x+.9*unit)]=255;variations['erase_actual_head']=g
g=gray.copy();x,y,w,h=p['source_clef']['box'];g[y-2:y+h+2,x-2:x+w+2]=255;variations['erase_actual_lower_clef']=g
g=gray.copy();rail=p['source_partner']['source_rail']['actual_rail'];x=(rail['x_start']+rail['x_end'])/2;y=rail['slope']*x+rail['intercept'];g[round(y-1.3*unit):round(y+1.3*unit),round(x-.5*unit):round(x+.5*unit)]=255;variations['erase_actual_pair_rails']=g
g=gray.copy();s=p['actual_written_value']['stem'];a,b=sorted([s['head_y'],s['free_y']]);g[round(a+unit):round(b-unit),round(s['x']-.25*unit):round(s['x']+.25*unit)]=255;variations['erase_candidate_stem']=g
for name,g in variations.items():
    file=OUT/(name+'.png');cv2.imwrite(str(file),g);r=plan(file,primary,tokens,seg,unit);assert not r['proposals'],name;rows.append({'name':name,'passed':True});(OUT/(name+'.json')).write_text(json.dumps(r,indent=2))
# Changing the proposed decoder sign must not alter a pixel-based clef read.
wrong_tokens=json.loads(tokens.read_text())
for t in wrong_tokens[0]:
    if t['rhythm'].startswith('clef'):t['rhythm']='clef_C3'
from source_clef_context import build
c=build(gray,seg,wrong_tokens);assert clef_at(c,0,p['actual_head']['center'][0])[0]==('G',2,0)and clef_at(c,1,p['actual_head']['center'][0])[0]==('F',4,0);rows.append({'name':'decoder_clef_sign_not_used_as_answer','passed':True})
context=copy.deepcopy(base['clef_context']);context['by_staff']['1'].append({'source_x':p['actual_head']['center'][0]-unit,'accepted':False});assert clef_at(context,1,p['actual_head']['center'][0])is None;rows.append({'name':'unread_midstaff_clef_blocks_context','passed':True})
changed_seg=copy.deepcopy(seg);changed_seg['heads'].append(copy.deepcopy(p['actual_head']));r=plan(image,primary,tokens,changed_seg,unit);assert not r['proposals'];rows.append({'name':'duplicate_source_heads_make_ownership_ambiguous','passed':True})
current=folder/'source.candidate.musicxml';target=OUT/'positive.musicxml';audit=apply(base,current,target);assert len(audit['changes'])==1;schema().assertValid(etree.parse(str(target)));assert native(current.read_text(encoding='utf-8'))==native(target.read_text(encoding='utf-8'));rows.append({'name':'physical_staff_only_sound_and_schema_preserved','passed':True})
again=OUT/'again.musicxml';a=apply(base,target,again);assert not a['changes']and again.read_bytes()==target.read_bytes();rows.append({'name':'already_correct_staff_byte_idempotence','passed':True})
for name,mutation in [('pitch',lambda n:n.find('pitch/step').__setattr__('text','C')),('type',lambda n:n.find('type').__setattr__('text','eighth')),('duplicate',None)]:
    r=ET.parse(current);notes=r.findall('part/measure')[0].findall('note');matches=[n for n in notes if n.findtext('pitch/step')=='B'and n.findtext('pitch/octave')=='2'and n.findtext('staff')=='1'];assert len(matches)==1;n=matches[0]
    if mutation:mutation(n)
    else:r.findall('part/measure')[0].append(copy.deepcopy(n))
    file=OUT/(name+'.musicxml');r.write(file,encoding='utf-8',xml_declaration=True);out=OUT/(name+'-out.musicxml');a=apply(base,file,out);assert not a['changes'];rows.append({'name':'current_'+name+'_change_rejected','passed':True})
stale=copy.deepcopy(base);stale['source_inputs'][0]['sha256']='0'*64
try:apply(stale,current,OUT/'stale.musicxml')
except AssertionError:pass
else:raise AssertionError('stale image accepted')
rows.append({'name':'stale_source_inputs_rejected','passed':True});result={'passed':len(rows),'total':14,'all_passed':len(rows)==14,'rows':rows};(OUT/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k!='rows'}))
