"""Reread only actual vacant glyphs at source-corrected vocal attacks."""
import copy
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
import cv2
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'round82'),str(ROOT/'round78'),str(ROOT/'round77'),str(ROOT/'round76'),str(ROOT/'round75'),str(ROOT/'round72'),str(ROOT/'scripts'),str(ROOT.parent/'optimal-omr/scripts')]
from copisteria_current_lyrics import plan
from source_lyric_characters import characters
from source_glyph_groups import glyph_groups
from source_lyric_spacing import engine
from current_source_ownership import provenance
from xml_events import analyze
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))

def refine(work,page,output,gray=None):
    output=Path(output);output.mkdir(parents=True,exist_ok=False);folder=f'{work}/page-{page:02}';source=ROOT/'round72/pages'/folder/'source.png'
    rowsfile=ROOT/'round78/tight-rows-v2'/folder/'rows.json';data=load(rowsfile);result=copy.deepcopy(data);candidate=ROOT/'round82/music-candidates-v1'/folder/'candidate.musicxml'
    case=ROOT/'round73/copisteria-first-v1'/folder;owning=plan(case,candidate,rowsfile);audit=load(candidate.with_name('audit.json'))
    changed={(r['part'],r['measure'])for r in audit['measure_changes']};sourceowners=provenance(folder)
    root=ET.parse(candidate).getroot();notes=list(root.iter('note'));events=analyze(candidate)[1]
    if gray is None:gray=cv2.imread(str(source),0)
    rowparts={};rowverses={}
    for p in owning['proposals']:
        rowparts.setdefault(p['source_row_id'],set()).add(p['role']['part']);rowverses.setdefault(p['source_row_id'],set()).add(p['verse'])
    reads=[];support=[]
    for row in result['rows']:
        rid=row['row_id']
        if len(rowparts.get(rid,set()))!=1 or len(rowverses.get(rid,set()))!=1:continue
        part=next(iter(rowparts[rid]));targets=[]
        for i,(n,e,o)in enumerate(zip(notes,events,sourceowners)):
            p=o.get('proof')
            if(e['part'],e['measure_index'])not in changed or e['part']!=part or e['rest']or e['grace']or n.find('chord')is not None or n.findall('lyric')or not p:continue
            # Row physical staff must match original source staff by its anchor
            # assignments, not by the document's largest system role count.
            matching=[p for p in owning['proposals']if p['source_row_id']==rid and p['role']['part']==part]
            native_staff={p['note']['source_staff']for p in matching}
            if native_staff!={o['proof']['source_staff_index']}:continue
            b=o['proof']['source_box'];targets.append({'ordinal':i,'x':(b[0]+b[2])/2})
        groups=glyph_groups(gray,row);existing=characters(row)
        # A second bounding proposal comes only from darker source ink. OCR
        # still receives untouched source pixels, never a thresholded glyph.
        darkgroups=glyph_groups(np.where(gray<100,gray,255).astype(np.uint8),row)
        for g in groups:
            slots=[t for t in targets if abs(t['x']-g['x'])<.45*row['unit']]
            if len(slots)!=1 or g['height']<.65*(row['bottom']-row['top'])or not .5<g['width']/g['height']<1.5:continue
            prior=[c for c in existing if abs(c['x']-g['x'])<.35*row['unit']]
            if len(prior)>1 or prior and prior[0]['confidence']>=.9:continue
            h=row['bottom']-row['top'];x0=max(0,round(g['box'][0]-.12*h));x1=min(gray.shape[1],round(g['box'][2]+.12*h));y0=max(0,round(row['top']-.12*h));y1=min(gray.shape[0],round(row['bottom']+.12*h));views=[]
            boxes=[('full_source_glyph_extent',[x0,y0,x1,y1])]
            core=[d for d in darkgroups if abs(d['x']-g['x'])<.3*row['unit']and d['height']>=.8*g['height']]
            if len(core)==1:
                d=core[0];boxes.append(('dark_source_ink_bounding_proposal',[max(0,round(d['box'][0]-.12*h)),y0,min(gray.shape[1],round(d['box'][2]+.12*h)),y1]))
            for kind,box in boxes:
                x0,y0,x1,y1=box
                for padfactor in [.2,.5]:
                    pad=round(padfactor*h);view=cv2.copyMakeBorder(gray[y0:y1,x0:x1],pad,pad,pad,pad,cv2.BORDER_CONSTANT,value=255)
                    file=output/f'row-{rid}-glyph-{len(reads):03}-view-{len(views)}.png';cv2.imwrite(str(file),view);np.save(file.with_suffix('.npy'),np.asarray([x0,y0,x1,y1,pad]))
                    answer=engine()(view,use_det=False,use_cls=False,use_rec=True)
                    views.append({'source_box':box,'bounding_proposal':kind,'padding':pad,'view':str(file),'texts':list(answer.txts or []),'scores':list(map(float,answer.scores)),
                        'source_pixels_untouched_within_crop':True,'full_glyph_pixel_retention_not_asserted':kind!='full_source_glyph_extent'})
            evidence={'source_row_id':rid,'glyph':g,'views':views,'same_source_and_model_correlated':True,'not_calibrated_accuracy':True,'target':slots[0]};reads.append(evidence)
            high=[v for v in views if len(v['texts'])==1 and len(v['texts'][0])==1 and'\u4e00'<=v['texts'][0]<='\u9fff'and v['scores'][0]>=.9]
            if len(high)<2 or len({v['texts'][0]for v in high})!=1:continue
            stable=[kind for kind,box in boxes if len([v for v in high if v['bounding_proposal']==kind])==2]
            if not stable:continue
            text=high[0]['texts'][0]
            if prior and prior[0]['text']!=text:continue
            score=min(v['scores'][0]for v in high);bound=[]
            for segment in row['segments']:
                for c in segment['characters']:
                    proof=c.get('source_glyph_proof')
                    if proof and proof['box']==g['box']:bound.append(c)
            if bound:
                if len(bound)!=1 or bound[0]['text']!=text:continue
                c=bound[0];c['original_confidence_before_source_isolation']=c['confidence'];c['confidence']=max(c['confidence'],score);c['source_isolated_support']=evidence
            else:
                x0,y0,x1,y1=g['box'];c={'text':text,'confidence':score,'box':[[x0,y0],[x1,y0],[x1,y1],[x0,y1]],'source_glyph_proof':g,
                    'source_position_basis':'unique_original_glyph_at_source_corrected_vocal_attack','source_isolated_support':evidence}
                row['segments'].append({'text':text,'confidence':score,'box':c['box'],'characters':[c]})
            support.append({'source_row_id':rid,'text':text,'glyph':g,'support':evidence})
    result['source_isolated_rereads']=reads;result['source_isolated_supports']=support;result['reference_used']=False
    (output/'rows.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');return result
