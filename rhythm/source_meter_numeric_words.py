"""One/two-digit stacked meters, using generic-font complete numeric words.

No decoder numerator, score title, page index, or reference XML is read.
Legacy single-digit classification thresholds remain unchanged.
"""
import functools,hashlib,math,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
from accidental_shapes import normalize
from source_meter_glyphs import classify as single_classify
from octave_lines import staff_lines

def full_staff_barline(gray,digit,staff,u):
    x,y,w,h=digit['box'];ys=staff_lines(staff,x+w/2);a,b=round(ys[0]),round(ys[-1]);columns=[]
    for xx in range(x,x+w):
        pixels=gray[a:b+1,xx]<130
        if pixels.size and float(pixels.mean())>=.97:columns.append(xx)
    if not columns:return None
    runs=[]
    for xx in columns:
        if not runs or xx!=runs[-1][-1]+1:runs.append([])
        runs[-1].append(xx)
    best=max(runs,key=len)
    if len(best)<.25*u:return None
    return {'source_box':[best[0],a,len(best),b-a+1],'minimum_vertical_support':.97,'actual_full_staff_height_spaces':float((b-a)/u),'reason':'unpaired_digit_hypothesis_is_a_uniform_vertical_staff_barline'}

@functools.lru_cache(maxsize=1)
def word_templates():
    rows=[]
    for fname in ['Bravura.otf','Leland.otf']:
        font=ImageFont.truetype(str(ROOT/'accidental-cnn/fonts'/fname),120)
        for value in range(100):
            text=''.join(chr(0xe080+int(c))for c in str(value));box=font.getbbox(text);im=Image.new('L',(400,180),255);ImageDraw.Draw(im).text((20-box[0],20-box[1]),text,font=font,fill=0);raw=(np.asarray(im)<145).astype('uint8');ys,xs=np.where(raw>0);ink=normalize(raw);rows.append({'value':value,'font':fname,'aspect':float((xs.max()-xs.min()+1)/(ys.max()-ys.min()+1)),'ink':ink,'dt':cv2.distanceTransform(1-ink,cv2.DIST_L2,3)})
    return rows

def classify_word(raw):
    yy,xx=np.where(raw>0)
    if not len(xx):return {'value':None,'accepted':False}
    aspect=float((xx.max()-xx.min()+1)/(yy.max()-yy.min()+1));a=normalize(raw);dt=cv2.distanceTransform(1-a,cv2.DIST_L2,3);best={}
    for t in word_templates():
        b=t['ink'];distance=float((t['dt'][a>0].mean()+dt[b>0].mean())/2);iou=float(np.sum((a>0)&(b>0))/max(1,np.sum((a>0)|(b>0))));r={'value':t['value'],'font':t['font'],'distance':distance,'iou':iou,'score':distance+2*(1-iou),'aspect_log_error':abs(math.log(aspect/t['aspect']))}
        if r['value']not in best or r['score']<best[r['value']]['score']:best[r['value']]=r
    rr=sorted(best.values(),key=lambda r:r['score']);top=rr[0];margin=rr[1]['score']-top['score'];accepted=top['value']>=10 and top['distance']<1.1 and top['iou']>.55 and margin>.25 and top['aspect_log_error']<.18
    return {**top,'margin':margin,'accepted':accepted,'alternatives':rr[:3],'classification_source':'generic_smufl_numeric_word_fonts_only','character_count_used_as_answer':False}

def detect(gray,segmentation):
    results=[];rejected=[];barline_fragments=[]
    for si,staff in enumerate(segmentation['staffs']):
        left=round(min(p['source_lines'][0][0]for p in staff['points']));right=round(max(p['source_lines'][0][0]for p in staff['points']));u=float(np.mean(np.diff(staff_lines(staff,(left+right)/2))));top=min(staff_lines(staff,left)[0],staff_lines(staff,right)[0]);bottom=max(staff_lines(staff,left)[-1],staff_lines(staff,right)[-1]);xa=max(0,left-round(u));xb=min(gray.shape[1],right+round(u));ya=max(0,round(top-.7*u));yb=min(gray.shape[0],round(bottom+.7*u));ink=(gray[ya:yb,xa:xb]<145).astype('uint8')*255;horizontal=cv2.morphologyEx(ink,cv2.MORPH_OPEN,np.ones((1,max(3,round(3*u))),np.uint8));clean=cv2.subtract(ink,horizontal);clean=cv2.morphologyEx(clean,cv2.MORPH_CLOSE,np.ones((max(2,round(.18*u)),1),np.uint8))
        for xx in range(clean.shape[1]):
            mid=round(staff_lines(staff,xa+xx)[2]-ya);clean[max(0,mid-1):min(clean.shape[0],mid+1),xx]=0
        _,labels,stats,_=cv2.connectedComponentsWithStats(clean);components=[]
        for label,(x,y,w,h,area)in enumerate(stats[1:],1):
            x,y,w,h,area=map(int,(x,y,w,h,area));cx,cy=xa+x+w/2,ya+y+h/2;ys=staff_lines(staff,cx)
            if not .3*u<w<4.2*u or not 1.5*u<h<2.4*u or area<.45*u*u:continue
            half=min([0,1],key=lambda k:abs(cy-ys[1+2*k]))
            if abs(cy-ys[1+2*half])>.32*u:continue
            glyph=(labels[y:y+h,x:x+w]==label).astype('uint8');word=classify_word(glyph);classification=word if word['accepted']or w>=2.1*u else single_classify(glyph);components.append({'half':half,'center':[cx,cy],'box':[xa+x,ya+y,w,h],'local_box':[x,y,w,h],'label':label,'glyph_sha256':hashlib.sha256(glyph.tobytes()).hexdigest(),'classification':classification,'component_labels':[label]})
        # If font kerning leaves a white gap, assemble only two separately
        # accepted adjacent digits, then verify their complete generic word.
        combined=[];consumed=set();unsupported_words=[];suppressed=set()
        for half in [0,1]:
            atoms=sorted([c for c in components if c['half']==half and c['classification']['accepted']and c['classification']['value']<10],key=lambda c:c['box'][0])
            clusters=[]
            for atom in atoms:
                if not clusters:clusters.append([atom]);continue
                previous=clusters[-1][-1];gap=atom['box'][0]-(previous['box'][0]+previous['box'][2])
                if 0<=gap<.65*u and abs(atom['center'][1]-previous['center'][1])<.22*u:clusters[-1].append(atom)
                else:clusters.append([atom])
            for cluster in clusters:
                if len(cluster)>2:
                    suppressed.update(c['label']for c in cluster);unsupported_words.append({'half':half,'members':cluster,'reason':'more_than_two_adjacent_numeric_characters_unsupported'})
            for a,b in zip(atoms,atoms[1:]):
                if a['label']in suppressed or b['label']in suppressed:continue
                ax,ay,aw,ah=a['local_box'];bx,by,bw,bh=b['local_box'];gap=bx-(ax+aw)
                if not 0<=gap<.65*u or abs(a['center'][1]-b['center'][1])>.22*u:continue
                if a['classification']['value']==0:continue
                x,y=min(ax,bx),min(ay,by);w,h=max(ax+aw,bx+bw)-x,max(ay+ah,by+bh)-y
                if w>=4.2*u:continue
                glyph=np.isin(labels[y:y+h,x:x+w],[a['label'],b['label']]).astype('uint8');c=classify_word(glyph);expected=10*a['classification']['value']+b['classification']['value']
                # When the whole word's runner-up differs in a character
                # already independently classified with the unchanged single
                # digit margin, that character evidence disambiguates it.
                # All whole-word absolute shape/aspect gates still apply.
                fit=c['value']==expected and c['distance']<1.1 and c['iou']>.55 and c['aspect_log_error']<.18
                if not fit:continue
                if not c['accepted']:
                    c={**c,'accepted':True,'acceptance_basis':'two_independently_accepted_characters_and_consistent_whole_word_absolute_shape','independent_characters':[{'value':a['classification']['value'],'margin':a['classification']['margin']},{'value':b['classification']['value'],'margin':b['classification']['margin']}],'whole_word_margin_alone_insufficient':True}
                combined.append({'half':half,'center':[xa+x+w/2,ya+y+h/2],'box':[xa+x,ya+y,w,h],'glyph_sha256':hashlib.sha256(glyph.tobytes()).hexdigest(),'classification':c,'component_labels':[a['label'],b['label']],'separate_digit_word_also_verified':True});consumed.update([a['label'],b['label']])
        digits=[c for c in components if c['label']not in consumed|suppressed]+combined
        paired_labels=set()
        for upper in [d for d in digits if d['half']==0]:
            lower=[d for d in digits if d['half']==1 and abs(d['center'][0]-upper['center'][0])<.3*u]
            if len(lower)!=1:continue
            lower=lower[0];n,d=upper['classification'],lower['classification'];row={'staff_index':si,'x':(upper['center'][0]+lower['center'][0])/2,'unit':u,'numerator':n['value'],'denominator':d['value'],'upper':upper,'lower':lower,'accepted':n['accepted']and d['accepted']and n['value']>0 and d['value']in [2,4,8,16,32,64],'basis':'actual_stacked_numeric_words_shape_and_five_line_geometry','model_meter_used':False}
            paired_labels.update(upper['component_labels']+lower['component_labels'])
            (results if row['accepted']else rejected).append(row)
        for digit in digits:
            if not digit['classification']['accepted']or any(label in paired_labels for label in digit['component_labels']):continue
            barline=full_staff_barline(gray,digit,staff,u)
            if barline is not None:barline_fragments.append({'staff_index':si,'candidate':digit,'source_barline_proof':barline});continue
            absent={'classification':{'accepted':False,'value':None},'not_observed':True}
            rejected.append({'staff_index':si,'x':digit['center'][0],'unit':u,'upper':digit if digit['half']==0 else absent,'lower':digit if digit['half']==1 else absent,'accepted':False,'reason':'only_one_half_of_possible_numeric_signature','model_meter_used':False})
        for word in unsupported_words:
            first=word['members'][0];absent={'classification':{'accepted':False,'value':None},'not_observed':True};rejected.append({'staff_index':si,'x':first['center'][0],'unit':u,'upper':first if word['half']==0 else absent,'lower':first if word['half']==1 else absent,'accepted':False,'reason':word['reason'],'members':word['members'],'model_meter_used':False})
    return {'accepted':results,'review':rejected,'discarded_barline_fragments':barline_fragments,'supported':'one_or_two_digit_stacked_numeric_meter','absence_certifies_no_change':False}
