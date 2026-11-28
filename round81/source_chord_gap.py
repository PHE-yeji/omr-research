"""Recover source-supported beamed notes in exact interior forward gaps.

Requires independent segmentation/token, actual clef/line/head/stem/beam ink,
and a source crop detector reread. No expected sequence/text/count is an input.
"""
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path
import cv2
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'round68'),str(ROOT/'round74'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT.parent/'optimal-omr/scripts')]
from source_backbone_values import read as value
from source_actual_line_clef import read as clef_reader
from source_consensus_ruler_pitch import read as pitch_reader
from octave_lines import staff_lines
from xml_events import analyze
from source_filled_chord_clusters import read as cluster_reader
from beam_graph import physical_line
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def plan(case,candidate,gray=None,segmentation=None):
    case,candidate=Path(case),Path(candidate);work,page=case.parent.name,case.name;folder=f'{work}/{page}'
    segfile=ROOT/'round72/homr-first-v1'/folder/'segmentation.json'
    tokfile=ROOT/'round72/homr-first-v1'/folder/'tokens.json'
    ownfile=ROOT/'round73/source-provenance-v1'/folder/'provenance.json'
    removefile=ROOT/'round74/combined-candidates-v2'/folder/'audit.json'
    lineagefile=ROOT/'round78/music-recovery-v1'/folder/'audit.json'
    cropsfile=ROOT/'round79/crop-detector-v1/results.json'
    source=case/'source.png'
    inputs=[source,case/'layout.json',candidate,segfile,tokfile,ownfile,removefile,lineagefile,cropsfile]
    seg=segmentation if segmentation is not None else load(segfile)
    overridden=gray is not None or segmentation is not None
    if gray is None:gray=cv2.imread(str(source),0)
    tokens=[t for v in load(tokfile)for t in v]
    removed={int(i)for i,r in load(removefile)['synthetic_tail_changes'].items()if r['remove']}
    original=[r for i,r in enumerate(load(ownfile)['notes'])if i not in removed]
    prior=[None if r['old_ordinal']is None else original[r['old_ordinal']]for r in load(lineagefile)['lineage']]
    next_lineage=ROOT/'round79/music-recovery-v1'/folder/'audit.json'
    next_owners=[None if r['old_ordinal']is None else prior[r['old_ordinal']]for r in load(next_lineage)['lineage']]
    last_lineage=ROOT/'round80/music-recovery-v1'/folder/'audit.json'
    provenance=[None if r['old_ordinal']is None else next_owners[r['old_ordinal']]for r in load(last_lineage)['lineage']]
    inputs += [next_lineage,last_lineage,ROOT/'round68/source_filled_chord_clusters.py']
    root=ET.parse(candidate).getroot();notes=list(root.iter('note'));events=analyze(candidate)[1]
    assert len(notes)==len(events)==len(provenance)
    ids={id(n):i for i,n in enumerate(notes)};layout=load(case/'layout.json')
    crops={r['independent_head_id']:r for r in load(cropsfile)if r['work']==work and r['page']==int(page.split('-')[-1])}
    assert all(r['source_sha256']==sha(source)for r in crops.values())
    proposals=[];reviews=[]
    for pi,part in enumerate(root.findall('part'),1):
        divisions=1;active_clef={};fifths=None
        for mi,m in enumerate(part.findall('measure'),1):
            for a in m.findall('attributes'):
                if a.findtext('divisions'):divisions=int(a.findtext('divisions'))
                if a.findtext('key/fifths')is not None:fifths=int(a.findtext('key/fifths'))
                for c in a.findall('clef'):active_clef[c.get('number','1')]=(c.findtext('sign'),int(c.findtext('line')),int(c.findtext('clef-octave-change','0')))
            children=list(m);clock=F(0)
            for ci,ch in enumerate(children):
                if ch.tag=='backup':clock-=F(ch.findtext('duration'))/divisions;continue
                if ch.tag=='note':
                    if ch.find('chord')is None and ch.find('grace')is None:clock+=F(ch.findtext('duration','0'))/divisions
                    continue
                if ch.tag!='forward':continue
                duration=F(ch.findtext('duration'))/divisions;onset=clock;clock+=duration
                typ={F(1,2):'eighth',F(1,4):'16th'}.get(duration)
                if typ is None or not 0<ci<len(children)-1:continue
                left,right=ci-1,ci+1
                while left>=0 and children[left].tag=='direction':left-=1
                while right<len(children)and children[right].tag=='direction':right+=1
                if left<0 or right>=len(children):continue
                before,after=children[left],children[right]
                if any(n.tag!='note'or n.find('pitch')is None or n.find('grace')is not None for n in [before,after]):continue
                ai,bi=ids[id(before)],ids[id(after)];ea,eb=events[ai],events[bi]
                if after.find('chord')is not None or any(ea[k]!=eb[k]for k in ['part','measure_index','voice','staff']):continue
                if ch.findtext('voice',ea['voice'])!=ea['voice']or F(ea['onset'])+F(ea['duration'])!=onset or F(eb['onset'])!=clock:continue
                pa,pb=provenance[ai],provenance[bi]
                if not pa or not pb:continue
                pa,pb=pa['proof'],pb['proof']
                if not pa or not pb or not pa.get('source_box')or not pb.get('source_box')or pa['source_staff_index']!=pb['source_staff_index']:continue
                si=pa['source_staff_index'];qa,qb=pa['source_box'],pb['source_box'];xa,ya=(qa[0]+qa[2])/2,(qa[1]+qa[3])/2;xb,yb=(qb[0]+qb[2])/2,(qb[1]+qb[3])/2
                review={'part':pi,'measure':mi,'onset':str(onset),'stage':'neighbors','native_staff':si};reviews.append(review)
                if xa>=xb:continue
                st=layout['staves'][si];possible=[]
                for physical,staff in enumerate(seg['staffs']):
                    ys=staff_lines(staff,(xa+xb)/2);u=float(np.median(np.diff(ys)))
                    if max(abs(ys[0]-st['y0']),abs(ys[-1]-st['y1']))<.5*u:possible.append((physical,staff,u))
                if len(possible)!=1:continue
                review['stage']='staff-agreement'
                physical,staff,u=possible[0]
                choices=[]
                for hi,h in enumerate(seg['heads']):
                    x,y=h['center']
                    if not xa+.4*u<x<xb-.4*u or abs(y-(ya+(yb-ya)*(x-xa)/(xb-xa)))>3*u:continue
                    if min(abs(y-float(np.mean(staff_lines(s,x)) ))for s in seg['staffs'])+u<abs(y-float(np.mean(staff_lines(staff,x)))):continue
                    if any(n and n['pitched']and n['proof']and n['proof'].get('source_box')and n['proof']['source_staff_index']==si and
                        np.linalg.norm(np.asarray(h['center'])-[(n['proof']['source_box'][0]+n['proof']['source_box'][2])/2,(n['proof']['source_box'][1]+n['proof']['source_box'][3])/2])<.7*u for n in provenance):continue
                    choices.append((hi,h))
                review['head_choices']=[hi for hi,h in choices]
                if len(choices)!=1:continue
                review['stage']='unique-head'
                hi,h=choices[0];x,y=h['center'];crop=crops.get(hi)
                if not crop:continue
                cluster=cluster_reader(gray,h,staff,u)
                if not cluster['accepted']:continue
                review['stage']='positive-source-filled-cluster'
                cs=[s for s in layout['syms']if s.get('staff')==si and s['cls'].startswith('clef_')and s['box'][0]<x]
                if len(cs)!=1:continue
                b=cs[0]['box'];cp=clef_reader(gray,staff,[(b[0]+b[2])/2,(b[1]+b[3])/2])
                if not cp.get('accepted')or(cp['sign'],cp['line'],cp['octave_change'])!=active_clef.get(ea['staff']):continue
                review['stage']='actual-clef'
                if fifths is None or abs(fifths)>7:continue
                bar=layout['syms'][pa['symbol_index']].get('bar')
                bad=[s for s in layout['syms']if s.get('staff')==si and s.get('bar')==bar and s['box'][0]<x+.6*u and s['cls'].startswith(('accid_','tuplet','octave'))]
                if bad:continue
                direction=cluster['actual_common_stem']['direction'];up=direction=='up';bodies=[]
                for body in cluster['bodies']:
                    pp=pitch_reader(gray,body['head'],staff,(cp['sign'],cp['line'],cp['octave_change']),cp['unit'])
                    vv=value(gray,body['head'],staff,u,up,typ,0)
                    if pp is None or vv is None:break
                    index=pp['index'];step,octave='CDEFGAB'[index%7],index//7;order='BEADGCF'if fifths<0 else'FCGDAEB'
                    alter=(-1 if fifths<0 else 1)if step in order[:abs(fifths)]else 0
                    bodies.append({'head':body['head'],'source_shape':body['shape'],'source_value':vv,'source_pitch':pp,
                        'pitch':{'step':step,'alter':alter,'octave':octave},'index':index})
                if len(bodies)!=len(cluster['bodies']):continue
                review['stage']='source-body-pitches-and-values'
                # Independent detector rereads must contain one complete view
                # of all actual source bodies. Its count does not create bodies.
                complete=[];conflict=False
                reference={'G':32,'F':24,'C':28}[cp['sign']]-2*(cp['line']-1)+7*cp['octave_change']+4
                for v in crop['views']:
                    matches={};local_bad=False
                    for d in v['hits']:
                        if d['conf']<.8:continue
                        q=d['source_xyxy'];point=[(q[0]+q[2])/2,(q[1]+q[3])/2]
                        options=[i for i,body in enumerate(bodies)if np.linalg.norm(np.asarray(body['head']['center'])-point)<.35*u]
                        if len(options)!=1 or d['cls']!='note_'+typ:local_bad=True;continue
                        at=options[0]
                        if at in matches or d.get('attrs',{}).get('staff_position')!=str(bodies[at]['index']-reference):local_bad=True;continue
                        matches[at]=d
                    conflict|=local_bad
                    if len(matches)==len(bodies):complete.append({'target_staff_space':v['target_staff_space'],'hits_by_body':matches})
                if conflict or not complete:continue
                review['stage']='complete-source-detector-view'
                corroborating=[]
                for token in tokens:
                    if not token.get('image_coordinates')or token.get('rhythm')!={'eighth':'note_8','16th':'note_16'}[typ]:continue
                    for body in bodies:
                        p=body['pitch']
                        if token.get('pitch')==f"{p['step']}{p['octave']}"and token.get('lift')=={-1:'b',0:'_',1:'#'}[p['alter']]and np.linalg.norm(np.asarray(body['head']['center'])-token['image_coordinates'])<.65*u:corroborating.append(token)
                if not corroborating:continue
                review['stage']='independent-token-corroboration'
                # The source common beam must join an already owned neighbor,
                # establishing this voice, not only an empty XML time interval.
                primary_links=[]
                for side,n,owned in [('before',before,pa),('after',after,pb)]:
                    q=owned['source_box'];nh={'center':[(q[0]+q[2])/2,(q[1]+q[3])/2],'size':[q[2]-q[0],q[3]-q[1]]}
                    nv=value(gray,nh,staff,u,up,n.findtext('type'),len(n.findall('dot')))
                    if not nv or not nv['stack']['count']:continue
                    a=bodies[0]['source_value']['stack']['strokes'];bb=nv['stack']['strokes']
                    if not up:a=list(reversed(a));bb=list(reversed(bb))
                    left,right=sorted([(bodies[0]['source_value']['stem']['x'],a[0]['y']),(nv['stem']['x'],bb[0]['y'])])
                    rail=physical_line((gray<130).astype(np.uint8)*255,[*left,*right],u)
                    if rail:primary_links.append({'side':side,'source_rail':rail,'source_neighbor_value':nv})
                if not primary_links:continue
                overlapping=[e for e in events if e['part']==pi and e['measure_index']==mi and e['voice']==ea['voice']and e['staff']==ea['staff']and F(e['onset'])<clock and F(e['onset'])+F(e['duration'])>onset]
                if overlapping:continue
                review['stage']='accepted'
                bodies.sort(key=lambda b:b['index'])
                proposals.append({'part':pi,'measure':mi,'forward_child_index':ci,'forward_xml':ET.tostring(ch,encoding='unicode'),
                    'onset':str(onset),'duration':str(duration),'divisions':divisions,'voice':ea['voice'],'staff':ea['staff'],'type':typ,
                    'previous_ordinal':ai,'next_ordinal':bi,'owning_source_staff':si,'physical_staff':physical,'unit':u,
                    'independent_head_id':hi,'independent_fused_head':h,'source_cluster':cluster,'source_clef':cp,
                    'bodies':bodies,'complete_local_detector_views':complete,'independent_corroborating_tokens':corroborating,
                    'source_primary_beam_voice_links':primary_links,'effective_key_fifths':fifths,'reference_used':False,
                    'full_source_expressions_complete':False})
    return {'case':str(case.resolve()),'candidate':str(candidate.resolve()),'proposals':proposals,'reviews':reviews,
        'counterexample_source_override':overridden,'inputs':[{'path':str(p.resolve()),'sha256':sha(p)}for p in inputs],
        'reference_used':False,'whole_score_perfect_support_verified':False}
