"""Reclassify a false tie exposed by a recovered intervening source attack."""
import copy
import json
import sys
import xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path
import cv2
import numpy as np
from source_missing_beamed import ROOT,load,sha
sys.path[:0]=[str(ROOT/'round9'),str(ROOT.parent/'optimal-omr/scripts')]
from run_checks import schema
from lxml import etree
from xml_events import analyze
sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_backbone_values import stem
from source_clock import head_ink

def arc(gray,box,u):
    xa,ya,xb,yb=box;pad=.25*u;xa=max(0,round(xa-pad));ya=max(0,round(ya-pad));xb=min(gray.shape[1],round(xb+pad));yb=min(gray.shape[0],round(yb+pad))
    ink=(gray[ya:yb,xa:xb]<140).astype(np.uint8);_,labels,stats,_=cv2.connectedComponentsWithStats(ink);proofs=[]
    for label,(x,y,w,h,area)in enumerate(stats[1:],1):
        if x==0 or y==0 or x+w==ink.shape[1]or y+h==ink.shape[0]or w<2*u or not .2*u<h<2*u:continue
        yy,xx=np.where(labels==label);profile=[]
        for px in range(x,x+w):
            ys=np.sort(yy[xx==px])
            if not len(ys)or np.max(np.diff(ys),initial=0)>1.1:break
            profile.append([int(px+xa),float(np.median(ys)+ya),len(ys)])
        if len(profile)!=w:continue
        a=np.asarray(profile);t=(a[:,0]-a[0,0])/(w-1);poly=np.polyfit(t,a[:,1],2)
        if abs(poly[0])<1e-8:continue
        error=float(np.sqrt(np.mean((a[:,1]-np.polyval(poly,t))**2)));vertex=float(-poly[1]/(2*poly[0]));sag=float(abs(poly[0])/4)
        if not(.2<vertex<.8 and .2*u<sag<1.6*u and error<.12*u and np.percentile(a[:,2],95)<.45*u):continue
        proofs.append({'source_box':[int(x+xa),int(y+ya),int(w),int(h)],'actual_source_pixels':int(area),
            'all_component_columns_contiguous':True,'quadratic':poly.tolist(),'fit_rms':error,'vertex_fraction':vertex,'bulge_spaces':sag/u,'profile':profile})
    return proofs[0]if len(proofs)==1 else None

def plan(case,candidate,recovery,gray=None):
    case=Path(case);root=ET.parse(candidate).getroot();notes=list(root.iter('note'));events=analyze(candidate)[1]
    if gray is None:gray=cv2.imread(str(case/'source.png'),0)
    layout=load(case/'layout.json');mapping={r['old_ordinal']:r['new_ordinal']for r in recovery['lineage']if r['old_ordinal']is not None};result=[]
    owners=load(ROOT/'round73/source-provenance-v1'/case.parent.name/case.name/'provenance.json')['notes']
    for r in recovery['insertions']:
        p=r['proposal'];left,right=mapping[p['previous_ordinal']],mapping[p['next_ordinal']];middle=r['new_note_ordinal'];a,n,b=notes[left],notes[middle],notes[right];ea,en,eb=events[left],events[middle],events[right]
        if not any(t.get('type')=='start'for t in a.findall('tie'))or not any(t.get('type')=='stop'for t in b.findall('tie')):continue
        if any(ea[k]!=eb[k]or ea[k]!=en[k]for k in ['part','measure_index','voice','staff']):continue
        pitch=lambda e:(e['step'],e['octave'],e['alter'])
        if pitch(ea)!=pitch(eb)or pitch(ea)==pitch(en):continue
        if F(ea['onset'])+F(ea['duration'])!=F(en['onset'])or F(en['onset'])+F(en['duration'])!=F(eb['onset']):continue
        x=p['independent_head']['center'][0];u=p['unit'];candidates=[]
        for s in layout['syms']:
            if s.get('staff')!=p['owning_source_staff']or s['cls']!='curve'or not s['box'][0]<x<s['box'][2]:continue
            # The source context had exactly this note gap and two endpoints;
            # reject an arc ending outside the immediately adjacent source heads.
            y=p['independent_head']['center'][1]
            if min(abs(s['box'][1]-y),abs(s['box'][3]-y))>2*u:continue
            proof=arc(gray,s['box'],u)
            if not proof:continue
            nearby=[o for o in owners if o['pitched']and o['part']==p['part']and o['measure']==p['measure']and o['voice']==p['voice']and o.get('proof')and o['proof'].get('source_box')and o['proof']['source_staff_index']==p['owning_source_staff']]
            xpos=lambda o:(o['proof']['source_box'][0]+o['proof']['source_box'][2])/2
            endpoints={}
            for side,direction in [('before',-1),('after',1)]:
                options=[o for o in nearby if direction*(xpos(o)-x)>0]
                if not options:continue
                nearest=min(options,key=lambda o:abs(xpos(o)-x));q=nearest['proof']['source_box']
                h={'center':[(q[0]+q[2])/2,(q[1]+q[3])/2],'size':[q[2]-q[0],q[3]-q[1]]}
                if not head_ink(gray,{'head':h},u)['accepted']:continue
                stems=[v for up in [True,False]if(v:=stem(gray,h,u,up))is not None]
                if len(stems)==1:endpoints[side]=stems[0]
            if set(endpoints)!={'before','after'}:continue
            first,last=proof['profile'][0],proof['profile'][-1]
            if abs(first[0]-endpoints['before']['x'])>1.2*u or abs(last[0]-endpoints['after']['x'])>1.2*u:continue
            gaps=[first[1]-endpoints['before']['head_y'],last[1]-endpoints['after']['head_y']]
            if gaps[0]*gaps[1]<=0 or any(not .1*u<abs(g)<2*u for g in gaps):continue
            candidates.append({'symbol':s,'actual_arc':proof,'source_endpoint_stems':endpoints,'source_endpoint_head_gaps':gaps})
        if len(candidates)!=1:continue
        result.append({'left_ordinal':left,'right_ordinal':right,'restored_ordinal':middle,'part':p['part'],'measure':p['measure'],
            'source_arc':candidates[0],'reason':'actual_single_source_arc_spans_three_sequential_same_voice_attacks_with_different_middle_pitch',
            'reference_used':False})
    return result

def export(work,page,output):
    folder=f'{work}/page-{page:02}';case=ROOT/'round73/copisteria-first-v1'/folder;candidate=ROOT/'round79/final-candidates-v1'/folder/'candidate.musicxml';recovery=load(ROOT/'round79/music-recovery-v1'/folder/'audit.json')
    root=ET.parse(candidate).getroot();original=copy.deepcopy(root);notes=list(root.iter('note'));proposals=plan(case,candidate,recovery);edits=[]
    for p in proposals:
        part=root.findall('part')[p['part']-1];used={s.get('number','1')for s in part.findall('.//slur')};number=next(str(i)for i in range(1,17)if str(i)not in used)
        for key,kind in [('left_ordinal','start'),('right_ordinal','stop')]:
            i=p[key];n=notes[i];edits.append({'ordinal':i,'old_note_xml':ET.tostring(n,encoding='unicode')})
            for t in n.findall('tie'):
                if t.get('type')==kind:n.remove(t)
            notation=n.find('notations')
            if notation is None:notation=ET.SubElement(n,'notations')
            for t in notation.findall('tied'):
                if t.get('type')==kind:notation.remove(t)
            ET.SubElement(notation,'slur',{'type':kind,'number':number})
    output=Path(output);output.mkdir(parents=True,exist_ok=False);file=output/'candidate.musicxml';ET.ElementTree(root).write(file,encoding='utf-8',xml_declaration=True)
    schema().assertValid(etree.parse(str(file)))
    before,after=analyze(candidate)[1],analyze(file)[1]
    musical=lambda e:{k:v for k,v in e.items()if k not in ['ties','tie','slurs']}
    assert [musical(e)for e in before]==[musical(e)for e in after]
    restore=copy.deepcopy(root);rr=list(restore.iter('note'));parents={id(c):m for m in restore.iter()for c in m}
    for e in reversed(edits):
        n=rr[e['ordinal']];parent=parents[id(n)];at=list(parent).index(n);old=ET.fromstring(e['old_note_xml']);old.tail=n.tail;parent.remove(n);parent.insert(at,old)
    assert ET.tostring(restore)==ET.tostring(original)
    result={'candidate':str(file.resolve()),'candidate_sha256':sha(file),'proposals':proposals,'notation_edits':edits,
        'all_written_music_clocks_pitches_and_lyrics_exact':True,'reverse_restoration_exact':True,'schema_valid':True,
        'reference_used':False,'whole_score_perfect_support_verified':False}
    (output/'audit.json').write_text(json.dumps(result,indent=2));return result
