"""Source-only closure of an omitted interior open volta endpoint.

Require printed numeral, left hook, continuous horizontal line, full grand-
staff barline endpoint, later music on this system and exact homr provenance.
Never infer an endpoint from reference MusicXML, note counts or bar duration.
"""
import copy,hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from octave_lines import staff_lines
from tuplet_digits import templates,read_digit
from score_mapping import align
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def volta_templates():
    bank=templates();font=ImageFont.truetype('C:/Windows/Fonts/times.ttf',110)
    for value in list(range(2,10))+list('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ'):
        text=str(value);canvas=Image.new('L',(180,220),255);draw=ImageDraw.Draw(canvas);box=draw.textbbox((0,0),text,font=font);draw.text((20-box[0],20-box[1]),text,font=font,fill=0)
        from tuplet_digits import normalize
        bank.append({'value':value if isinstance(value,int)else'text:'+value,'font':'times.ttf','ink':normalize((np.asarray(canvas)<130).astype('uint8'))})
    return bank
def detect(image,segmentation,tokens,primary,candidate,measure_map):
    gray=cv2.imread(str(image),0);seg=json.loads(Path(segmentation).read_text());tt=json.loads(Path(tokens).read_text());flat=[(pi,ti,t)for pi,v in enumerate(tt,1)for ti,t in enumerate(v)];starts=[t for pi,ti,t in flat if t['rhythm'].startswith('voltaStart')];root=ET.parse(candidate).getroot();mm=root.findall('part/measure');xml_starts=[(mi,e)for mi,m in enumerate(mm,1)for e in m.findall('barline/ending')if e.get('type')=='start'];notes,reject=align(ET.parse(primary).getroot(),tt)
    if reject or len(starts)!=len(xml_starts):return {'proposals':[],'review':['exact_start_order_provenance_unavailable'],'reference_used':False}
    bank=volta_templates();proposals=[];reviews=[]
    for start,(mi,ending)in zip(starts,xml_starts):
        number=ending.get('number','');closed=any(e.get('number')==number and e.get('type')in ['stop','discontinue']for m in mm[mi-1:]for e in m.findall('barline/ending'))
        if closed or not number.isdigit()or not 2<=int(number)<=9 or not start.get('image_coordinates'):continue
        x,y=start['image_coordinates'];possible=[]
        for si in range(0,len(seg['staffs'])-1,2):
            staff=seg['staffs'][si];lines=staff_lines(staff,x);u=float(np.mean(np.diff(lines)))
            if .5*u<lines[0]-y<6*u:possible.append((si,u))
        if len(possible)!=1:continue
        si,u=possible[0];staff=seg['staffs'][si];lower=seg['staffs'][si+1];ya,yb=max(0,round(y-.75*u)),min(gray.shape[0],round(y+.75*u));ink=(gray[ya:yb]<150).astype('uint8')*255
        horizontal=cv2.morphologyEx(ink,cv2.MORPH_OPEN,np.ones((1,max(5,round(4*u))),np.uint8));_,labels,stats,_=cv2.connectedComponentsWithStats(horizontal);lines=[]
        for sx,sy,w,h,area in stats[1:]:
            sx,sy,w,h,area=map(int,(sx,sy,w,h,area));sy+=ya
            if abs(sx-x)<2*u and w>6*u and h<.3*u and abs(sy-y)<.75*u:lines.append((sx,sy,w,h))
        if len(lines)!=1:reviews.append({'measure':mi,'reason':'no_unique_actual_horizontal_volta_line'});continue
        sx,sy,w,h=lines[0];end=sx+w-1
        def hook(cx):
            patch=gray[sy+max(2,h):round(sy+1.25*u),max(0,round(cx-.12*u)):round(cx+.12*u)+1]
            return float(np.max(np.mean(patch<150,axis=0)))if patch.size else 0
        left_hook,right_hook=hook(sx),hook(end)
        if left_hook<.8 or right_hook>.3:reviews.append({'measure':mi,'reason':'not_a_left_hooked_open_end_bracket'});continue
        xa,xb,ga,gb=round(sx+.1*u),round(sx+1.7*u),round(sy+.1*u),round(sy+1.7*u);digit_ink=(gray[ga:gb,xa:xb]<150).astype('uint8');_,lab,boxes,_=cv2.connectedComponentsWithStats(digit_ink);digits=[]
        for label,(a,b,ww,hh,area)in enumerate(boxes[1:],1):
            if .5*u<hh<1.5*u and .3*u<ww<1.4*u and area>.12*u*u:digits.append((label,[xa+int(a),ga+int(b),int(ww),int(hh)]))
        if len(digits)!=1:reviews.append({'measure':mi,'reason':'numeral_not_isolated'});continue
        label,box=digits[0];classification=read_digit((lab==label).astype('uint8'),bank)
        if not classification['accepted']or classification['value']!=int(number):reviews.append({'measure':mi,'reason':'actual_numeral_not_confirmed','classification':classification});continue
        top=round(staff_lines(staff,end)[0]);bottom=round(staff_lines(lower,end)[-1]);score=np.mean(gray[top:bottom+1]<150,axis=0);columns=np.flatnonzero(score>.9);runs=[]
        for q in columns:
            if not runs or q>runs[-1][-1]+1:runs.append([])
            runs[-1].append(int(q))
        bars=[{'x':float(np.mean(r)),'min_x':r[0],'max_x':r[-1],'support':float(np.max(score[r]))}for r in runs if len(r)>=max(1,round(.05*u))]
        endpoints=[b for b in bars if abs(b['x']-end)<.65*u];left=[b for b in bars if b['x']<sx];right=[b for b in bars if b['x']>end+2*u]
        if len(endpoints)!=1 or not left or not right:reviews.append({'measure':mi,'reason':'endpoint_not_an_interior_full_grandstaff_barline'});continue
        startbar=max(left,key=lambda b:b['x']);finish=endpoints[0];span_bars=[b for b in bars if startbar['x']<b['x']<=finish['x']+.1*u]
        # Assign the leftmost actual bracketed source bar through baseline
        # note provenance, not the unreliable decoder barline attention point.
        first_boundary=min(b['x']for b in bars if b['x']>sx);votes=[]
        for n in notes:
            point=n['token'].get('image_coordinates')
            if not point:continue
            xx,yy=point
            if startbar['x']+.1*u<xx<first_boundary-.1*u and top-4*u<yy<bottom+4*u:
                mapped=measure_map.get(str(n['measure']),measure_map.get(n['measure']))
                if mapped is not None:votes.append(int(mapped))
        if len(votes)<2 or set(votes)!={mi}:reviews.append({'measure':mi,'reason':'source_note_measure_provenance_conflicts','votes':votes});continue
        target=mi+len(span_bars)-1
        if target>len(mm)or any(m.findall('barline/ending')for m in mm[mi:target]):continue
        same_right=mm[target-1].find('barline[@location="right"]/ending')
        if same_right is not None:continue
        proposals.append({'start_measure':mi,'end_measure':target,'ending_number':number,'type':'discontinue','source_staff_pair':[si,si+1],'line_box':[sx,sy,w,h],'digit_box':box,'digit':{k:v for k,v in classification.items()if k!='scores'},'source_full_height_endpoint':finish,'source_start_barline':startbar,'source_later_barline':min(right,key=lambda b:b['x']),'left_hook_support':left_hook,'right_hook_support':right_hook,'exact_note_provenance_count':len(votes),'reference_used':False})
    return {'proposals':proposals,'review':reviews,'reference_used':False,'source_candidate_sha256':sha(candidate),'source_image_sha256':sha(image)}
def apply(plan,candidate,image,target):
    assert sha(candidate)==plan['source_candidate_sha256']and sha(image)==plan['source_image_sha256'];root=ET.parse(candidate).getroot();mm=root.findall('part/measure')
    for proposal in plan['proposals']:
        m=mm[proposal['end_measure']-1];b=m.find('barline[@location="right"]')
        if b is None:b=ET.SubElement(m,'barline',location='right')
        assert b.find('ending')is None;node=ET.Element('ending',number=proposal['ending_number'],type='discontinue');repeat=b.find('repeat');b.insert(list(b).index(repeat),node)if repeat is not None else b.append(node)
    ET.ElementTree(root).write(target,encoding='utf-8',xml_declaration=True)
    sys.path.insert(0,str(ROOT.parent/'optimal-omr/scripts'));from xml_events import analyze
    assert analyze(Path(candidate))[1]==analyze(Path(target))[1]
if __name__=='__main__':
    OUT=ROOT/'round35';run=ROOT/'round34/unseen-new-work/first-inference';manifest=json.loads((run/'manifest.json').read_text());row=manifest['pages'][0];case=Path(row['case']);p=detect(case/'source.png',case/'segmentation.json',case/'tokens.json',case/'source.musicxml',row['candidate'],row['xml_boundary_measure_map']);(OUT/'volta-plan.json').write_text(json.dumps(p,indent=2));print(json.dumps(p,indent=2))
    if p['proposals']:apply(p,row['candidate'],case/'source.png',OUT/'mendelssohn-page1-volta.musicxml')
