"""Source-pixel short8va/8vb over a single complete attack.

Requires a real8 glyph, a short dash chain and a terminal towards the staff.
Written head geometry chooses sounding octaves; no pitch answers are inputs.
"""
import copy,hashlib,json,sys,xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'scripts'),str(ROOT.parent/'optimal-omr/scripts')]
from tuplet_digits import read_digit,templates
from octave_lines import staff_lines
from score_mapping import align,read_notes
from source_assignment import assign,head_spans
from repair_octave import written_index
from source_clock import head_ink
from ledger_pitch import read as read_ledger_pitch
from normalize_musicxml import normalize
from xml_events import analyze

def detect(image,segmentation):
    gray=cv2.imread(str(image),0);ink=(gray<110).astype(np.uint8)*255;staffs=segmentation['staffs']
    if not staffs:return []
    unit=float(np.median([(p['source_lines'][-1][1]-p['source_lines'][0][1])/4 for s in staffs for p in s['points']]))
    contours,hierarchy=cv2.findContours(ink,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_SIMPLE)
    if hierarchy is None:return []
    spans=[];bank=templates()
    for i,contour in enumerate(contours):
        if hierarchy[0][i][3]!=-1:continue
        x,y,w,h=cv2.boundingRect(contour)
        if not .7*unit<h<3.5*unit or not .32<w/h<1.05:continue
        child=hierarchy[0][i][2];holes=[]
        while child!=-1:
            if cv2.contourArea(contours[child])>=max(3,.02*w*h):holes.append(cv2.boundingRect(contours[child]))
            child=hierarchy[0][child][0]
        if len(holes)!=2:continue
        digit=read_digit((ink[y:y+h,x:x+w]>0).astype(np.uint8)*255,bank)
        if digit['value']!=8:continue
        y0=max(0,round(y-.25*h));y1=min(gray.shape[0],round(y+.45*h))
        band=ink[y0:y1,x+w:min(gray.shape[1],round(x+w+8*unit))]
        _,_,stats,_=cv2.connectedComponentsWithStats(band);dashes=[]
        for xx,yy,ww,hh,area in stats[1:]:
            if .18*h<=ww<=1.8*h and hh<=.28*h and ww>=1.5*hh and area>=3:dashes.append([int(x+w+xx),int(y0+yy),int(ww),int(hh)])
        dashes.sort()
        if not dashes or dashes[0][0]-x-w>.8*h:continue
        chain=[dashes[0]]
        for dash in dashes[1:]:
            prev=chain[-1]
            if dash[0]-(prev[0]+prev[2])>1.3*h or abs((dash[1]+dash[3]/2)-(prev[1]+prev[3]/2))>.23*h:break
            chain.append(dash)
        if not 2<=len(chain)<=3:continue
        slope,intercept=map(float,np.polyfit([d[0]+d[2]/2 for d in chain],[d[1]+d[3]/2 for d in chain],1))
        if abs(slope)>.12:continue
        last=chain[-1];end=last[0]+last[2];xa=max(0,round(end-.15*unit));xb=min(gray.shape[1],round(end+1.2*unit))
        ya=max(0,round(y-1.2*unit));yb=min(gray.shape[0],round(y+2.8*unit))
        mask=ink[ya:yb,xa:xb];joined=cv2.morphologyEx(mask,cv2.MORPH_CLOSE,np.ones((max(2,round(.3*unit)),1),np.uint8))
        vertical=cv2.morphologyEx(joined,cv2.MORPH_OPEN,np.ones((max(3,round(.35*unit)),1),np.uint8))
        _,_,boxes,_=cv2.connectedComponentsWithStats(vertical);options=[]
        for xx,yy,ww,hh,area in boxes[1:]:
            if ww>.35*unit or not .4*unit<hh<2.5*unit:continue
            bx,by=xa+int(xx),ya+int(yy);ly=slope*bx+intercept
            for direction in [1,-1]:
                attached=by if direction==1 else by+hh
                if abs(attached-ly)>.3*unit:continue
                for si,staff in enumerate(staffs):
                    ys=staff_lines(staff,(x+bx)/2);distance=ys[0]-(slope*(x+bx)/2+intercept)if direction==1 else slope*(x+bx)/2+intercept-ys[-1]
                    if .5*unit<distance<14*unit:options.append((distance,si,direction,[bx,by,int(ww),int(hh)]))
        if not options:continue
        _,si,direction,hook=min(options,key=lambda o:o[0]);finish=hook[0]+hook[2]
        # A stem crossing a continuing dotted line is not a terminal.
        strip=ink[y0:y1,finish:min(gray.shape[1],round(finish+3*h))]
        _,_,stats,_=cv2.connectedComponentsWithStats(strip)
        if any(ww>=.18*h and hh<=.28*h and ww>=1.5*hh and area>=3 for xx,yy,ww,hh,area in stats[1:]):continue
        spans.append({'digit_box':[x,y,w,h],'digit_classification':digit,'dash_boxes':chain,'hook_box':hook,
          'x_start':x,'x_end':finish,'slope':slope,'intercept':intercept,'staff_index':si,'direction':direction,'octaves':direction,
          'status':'closed','confirmed':True,'unit':unit,'source':'independent_actual8_shape_short_dash_chain_terminal_hook'})
    return spans

def plan(image,primary,tokens,segmentation,exclude_measures=()):
    gray=cv2.imread(str(image),0);root=ET.parse(primary).getroot();spans=detect(image,segmentation)
    if not spans:return {'source':str(image),'primary':str(primary),'spans':[],'changes':[],'review':[],'reference_used':False}
    notes,rejected=align(root,json.loads(Path(tokens).read_text()))
    if rejected:raise ValueError('Unverified note provenance prevents short octave repair')
    per_system=sum(int(p.findtext('measure/attributes/staves','1'))for p in root.findall('part'));offsets={};offset=0
    for pi,p in enumerate(root.findall('part'),1):offsets[pi]=offset;offset+=int(p.findtext('measure/attributes/staves','1'))
    assignments,_=assign(notes,segmentation,spans,gray,per_system,offsets,written_index)
    local_indices={id(n):i for p in root.findall('part')for m in p.findall('measure')for i,n in enumerate(m.findall('note'))}
    changes=[];review=[]
    for si,span in enumerate(spans):
        scoped=[(ni,n,a)for ni,n in enumerate(notes)for a in [assignments.get(ni)]if a is not None and si in a['span_indices']]
        if not scoped:continue
        if any(n['measure']in set(exclude_measures)for ni,n,a in scoped):continue
        if len({(n['part'],n['measure'],n['onset'],n['voice'])for ni,n,a in scoped})!=1:continue
        if any(a['assignment_ambiguous']or a.get('reading_order_conflict')or n['grace']for ni,n,a in scoped):continue
        centers=[a['head']['center']for ni,n,a in scoped]
        if max(p[0]for p in centers)-min(p[0]for p in centers)>.8*span['unit']:continue
        if not all(head_ink(gray,a,span['unit'])['accepted']for ni,n,a in scoped):continue
        # All actual heads in this single-attack source column must be owned;
        # a decoder omission cannot be silently certified as a full chord.
        staff=segmentation['staffs'][span['staff_index']];owned={a['head_id']for ni,n,a in scoped};missing=[]
        for hi,h in enumerate(segmentation['heads']):
            hx,hy=h['center'];ys=staff_lines(staff,hx)
            if span['x_start']-.5*span['unit']<=hx<=span['x_end']+.35*span['unit']and span['slope']*hx+span['intercept']+.3*span['unit']<hy<ys[-1]+3*span['unit']:
                if hi not in owned:missing.append(hi)
        if missing:
            review.append({'span_index':si,'reason':'short_scope_has_source_heads_without_complete_model_identity','head_ids':missing});continue
        chord=[]
        for ni,n,a in scoped:
            geometry=read_ledger_pitch(a['head'],staff,n['clef'],gray)
            if geometry is None or geometry['residual']>.35:break
            index=geometry['index'];written_octave=index//7;written_step='CDEFGAB'[index%7];sounding=written_octave+span['octaves']
            if written_step!=n['step']or n['octave']not in[written_octave,sounding]:break
            chord.append({'part':n['part'],'measure':n['measure'],'staff':n['staff'],'voice':n['voice'],'onset':n['onset'],
              'measure_note_index':local_indices[id(n['node'])],'token_index':n['token']['token_index'],'step':n['step'],
              'original_octave':n['octave'],'new_octave':sounding,'written_octave':written_octave,'head_id':a['head_id'],
              'head_center':a['head']['center'],'span_index':si,'geometry_residual':geometry['residual'],'pitch_geometry_evidence':geometry['evidence'],
              'basis':'actual_short8_scope_and_complete_single_attack_source_written_geometry'})
        if len(chord)!=len(scoped):continue
        changes.extend(c for c in chord if c['original_octave']!=c['new_octave'])
    return {'source':str(image),'primary':str(primary),'spans':spans,'changes':changes,'review':review,'reference_used':False,
      'clef_source_pixels_certified':False,'automatic_publication_approved':False}

def apply(plan,candidate,output):
    if not plan['changes']:
        if Path(candidate).resolve()!=Path(output).resolve():Path(output).write_bytes(Path(candidate).read_bytes())
        result={**plan,'applied_changes':0,'candidate_sha256':hashlib.sha256(Path(output).read_bytes()).hexdigest()}
        Path(output).with_suffix('.short-octave-audit.json').write_text(json.dumps(result,indent=2));return result
    root=ET.parse(candidate).getroot()
    scopes={}
    for c in plan['changes']:
        measure=root.findall('part')[c['part']-1].findall('measure')[c['measure']-1];node=measure.findall('note')[c['measure_note_index']]
        assert node.findtext('pitch/step')==c['step']and int(node.findtext('pitch/octave'))==c['original_octave']
        node.find('pitch/octave').text=str(c['new_octave'])
        scopes.setdefault((c['part'],c['measure'],c['staff'],c['span_index']),[]).append(node)
    for (pi,mi,staff,si),nodes in scopes.items():
        measure=root.findall('part')[pi-1].findall('measure')[mi-1];span=plan['spans'][si]
        # Preserve the source written register as well as sounding pitches.
        # Direction tags consume no musical time; stop at this attack's end.
        start=ET.Element('direction',placement='above'if span['direction']==1 else'below')
        dt=ET.SubElement(start,'direction-type');ET.SubElement(dt,'octave-shift',type='down'if span['direction']==1 else'up',size='8',number=str(staff));ET.SubElement(start,'staff').text=str(staff)
        stop=ET.Element('direction',placement='above'if span['direction']==1 else'below')
        dt=ET.SubElement(stop,'direction-type');ET.SubElement(dt,'octave-shift',type='stop',size='8',number=str(staff));ET.SubElement(stop,'staff').text=str(staff)
        measure.insert(list(measure).index(nodes[0]),start);measure.insert(list(measure).index(nodes[-1])+1,stop)
    _,before=analyze(candidate);raw=Path(output).with_suffix('.short-octave-raw.musicxml');ET.ElementTree(root).write(raw,encoding='utf-8',xml_declaration=True)
    normalize(raw,output);raw.unlink();_,after=analyze(output)
    invariant=lambda ee:[{k:v for k,v in e.items()if k not in['octave','accidental']}for e in ee]
    assert invariant(before)==invariant(after)
    assert sum(a['octave']!=b['octave']for a,b in zip(before,after))==len(plan['changes'])
    result={**plan,'applied_changes':len(plan['changes']),'closed_octave_scope_notations_added':len(scopes),'candidate_sha256':hashlib.sha256(Path(output).read_bytes()).hexdigest(),
      'note_count_rhythm_pitch_step_alter_preserved':True}
    Path(output).with_suffix('.short-octave-audit.json').write_text(json.dumps(result,indent=2));return result
