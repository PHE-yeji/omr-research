"""Recover an omitted filled quarter only in an explicit interior forward gap.

Independent source head, bare stem, clef, measured staff pitch, homr token,
neighboring pitch context and a unique exact scheduler gap must all agree.
No reference sequence or expected note count is accepted as an input.
"""
import copy
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path
import cv2
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'round74'),str(ROOT/'round73'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT.parent/'optimal-omr/scripts')]
from source_backbone_values import read as value
from source_actual_line_clef import read as clef_reader
from source_consensus_ruler_pitch import read as pitch_reader
from octave_lines import staff_lines
from xml_events import analyze

load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def plan(case,candidate,gray=None,segmentation=None):
    case,candidate=Path(case),Path(candidate);folder=f'{case.parent.name}/{case.name}'
    segfile=ROOT/'round72/homr-first-v1'/folder/'segmentation.json'
    tokenfile=ROOT/'round72/homr-first-v1'/folder/'tokens.json'
    ownfile=ROOT/'round73/source-provenance-v1'/folder/'provenance.json'
    clockfile=ROOT/'round74/combined-candidates-v2'/folder/'audit.json'
    if gray is None:gray=cv2.imread(str(case/'source.png'),0)
    seg=segmentation if segmentation is not None else load(segfile)
    tokens=[t for voice in load(tokenfile)for t in voice]
    own=load(ownfile)['notes'];removed={int(i)for i,r in load(clockfile)['synthetic_tail_changes'].items()if r['remove']}
    provenance=[r for i,r in enumerate(own)if i not in removed]
    root=ET.parse(candidate).getroot();notes=list(root.iter('note'));events=analyze(candidate)[1]
    assert len(notes)==len(events)==len(provenance)
    ids={id(n):i for i,n in enumerate(notes)}
    layout=load(case/'layout.json');proposal=[];review=[]
    for pi,part in enumerate(root.findall('part'),1):
        divisions=1;active_clef={};fifths=None
        for mi,measure in enumerate(part.findall('measure'),1):
            for a in measure.findall('attributes'):
                if a.findtext('divisions'):divisions=int(a.findtext('divisions'))
                if a.findtext('key/fifths')is not None:fifths=int(a.findtext('key/fifths'))
                for c in a.findall('clef'):active_clef[c.get('number','1')]=(c.findtext('sign'),int(c.findtext('line')),int(c.findtext('clef-octave-change','0')))
            children=list(measure);clock=F(0)
            for ci,child in enumerate(children):
                if child.tag=='backup':clock-=F(child.findtext('duration'))/divisions;continue
                if child.tag=='note':
                    if child.find('chord')is None and child.find('grace')is None:clock+=F(child.findtext('duration','0'))/divisions
                    continue
                if child.tag!='forward':continue
                duration=F(child.findtext('duration'))/divisions;onset=clock;clock+=duration
                if duration!=1 or not 0<ci<len(children)-1:continue
                before,after=children[ci-1],children[ci+1]
                if before.tag!='note'or after.tag!='note'or any(n.find('pitch')is None or n.find('chord')is not None or n.find('grace')is not None for n in [before,after]):continue
                ai,bi=ids[id(before)],ids[id(after)];ea,eb=events[ai],events[bi]
                if any(ea[k]!=eb[k]for k in ['part','measure_index','voice','staff']):continue
                if child.findtext('voice',ea['voice'])!=ea['voice']or F(eb['onset'])!=onset+1 or F(ea['onset'])+F(ea['duration'])!=onset:continue
                pa,pb=provenance[ai]['proof'],provenance[bi]['proof']
                if not pa or not pb or not pa.get('source_box')or not pb.get('source_box')or pa['source_staff_index']!=pb['source_staff_index']:continue
                qa,qb=pa['source_box'],pb['source_box'];xa,ya=(qa[0]+qa[2])/2,(qa[1]+qa[3])/2;xb,yb=(qb[0]+qb[2])/2,(qb[1]+qb[3])/2
                if xa>=xb:continue
                si=pa['source_staff_index'];native_staff=layout['staves'][si]
                choices=[]
                for hi,h in enumerate(seg['heads']):
                    x,y=h['center']
                    if not xa+1<x<xb-1:continue
                    possible=[]
                    for physical,staff in enumerate(seg['staffs']):
                        ys=staff_lines(staff,x);u=float(np.median(np.diff(ys)))
                        # Owning and independently segmented physical staves agree.
                        if max(abs(ys[0]-native_staff['y0']),abs(ys[-1]-native_staff['y1']))<.5*u:possible.append((physical,staff,u))
                    if len(possible)!=1:continue
                    physical,staff,u=possible[0]
                    if abs(y-(ya+(yb-ya)*(x-xa)/(xb-xa)))>2*u:continue
                    if any(p['proof']and p['proof'].get('source_box')and p['proof']['source_staff_index']==si
                        and np.linalg.norm(np.asarray(h['center'])-[(p['proof']['source_box'][0]+p['proof']['source_box'][2])/2,(p['proof']['source_box'][1]+p['proof']['source_box'][3])/2])<.7*u for p in provenance):continue
                    choices.append((hi,h,physical,staff,u))
                if len(choices)!=1:continue
                hi,h,physical,staff,u=choices[0];x,y=h['center']
                # Neither a second head nor an unexported owning detector note
                # may compete for the sole gap being recovered.
                if any(s['cls'].startswith('note')and s.get('staff')==si and abs((s['box'][0]+s['box'][2])/2-x)<.7*u and abs((s['box'][1]+s['box'][3])/2-y)<.7*u for s in layout['syms']):continue
                clefs=[s for s in layout['syms']if s.get('staff')==si and s['cls'].startswith('clef')and s['box'][0]<x]
                if len(clefs)!=1:continue
                cs=clefs[0];box=cs['box'];cp=clef_reader(gray,staff,[(box[0]+box[2])/2,(box[1]+box[3])/2])
                if not cp.get('accepted')or (cp['sign'],cp['line'],cp['octave_change'])!=active_clef.get(ea['staff']):continue
                pitched=pitch_reader(gray,h,staff,(cp['sign'],cp['line'],cp['octave_change']),cp['unit'])
                if pitched is None:continue
                index=int(pitched['index']);step='CDEFGAB'[index%7];octave=index//7
                # Unique independent recognition token at the same source head.
                matched=[t for t in tokens if t.get('image_coordinates')and
                    np.linalg.norm(np.asarray(t['image_coordinates'])-[x,y])<u and t.get('rhythm')=='note_4']
                if len(matched)!=1:continue
                token=matched[0]
                if token.get('pitch')!=f'{step}{octave}':continue
                # Use alteration only when the previous same-height source note
                # and effective key agree, with no intervening source mark.
                if ea['step']!=step or int(ea['octave'])!=octave:continue
                order='BEADGCF'if fifths is not None and fifths<0 else'FCGDAEB'
                if fifths is None or abs(fifths)>7:continue
                alter=(-1 if fifths<0 else 1)if step in order[:abs(fifths)]else 0
                if int(ea['alter'])!=alter:continue
                if token.get('lift')!={-1:'b',0:'_',1:'#'}[alter]:continue
                bad=[s for s in layout['syms']if s.get('staff')==si and xa+.5*u<(s['box'][0]+s['box'][2])/2<x+.6*u
                    and s['cls'].startswith(('acc','clef','octave','tuplet'))]
                if bad:continue
                values=[value(gray,h,staff,u,up,'quarter',0)for up in [True,False]]
                values=[v for v in values if v is not None]
                if len(values)!=1:continue
                # Avoid putting a new note in a filled/unknown polyphonic slot.
                overlapping=[e for e in events if e['part']==pi and e['measure_index']==mi and e['voice']==ea['voice']
                    and e['staff']==ea['staff']and F(e['onset'])<onset+1 and F(e['onset'])+F(e['duration'])>onset]
                if overlapping:continue
                proposal.append({'part':pi,'measure':mi,'forward_child_index':ci,'forward_xml':ET.tostring(child,encoding='unicode'),
                    'onset':str(onset),'duration':'1','divisions':divisions,'voice':ea['voice'],'staff':ea['staff'],
                    'pitch':{'step':step,'alter':alter,'octave':octave},'previous_ordinal':ai,'next_ordinal':bi,
                    'owning_source_staff':si,'physical_staff':physical,'independent_head_id':hi,'independent_head':h,
                    'source_clef':cp,'source_pitch':pitched,'source_value':values[0],'independent_recognition_token':token,
                    'effective_key_fifths':fifths,'alteration_basis':'same_source_staff_height_as_previous_note_and_effective_key_with_matching_independent_token',
                    'no_existing_detector_head_owner':True,'reference_used':False,
                    'source_expressions_and_total_score_completeness_verified':False})
    return {'case':str(case.resolve()),'candidate':str(candidate.resolve()),'proposals':proposal,'review':review,
        'source_override_for_counterexample':segmentation is not None,'reference_used':False,
        'inputs':[{'path':str(p.resolve()),'sha256':sha(p)}for p in [case/'source.png',case/'layout.json',candidate,segfile,tokenfile,ownfile,clockfile]],
        'whole_score_perfect_support_verified':False}
