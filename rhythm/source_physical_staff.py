"""Uniquely recover physical staff for an unowned model note from source.

Only a note absent from the original one-to-one head assignment is eligible.
Use locally read source clefs, exact pitch lattice, source values, a complete
paired rail with an already owned partner, and conflict-free global ownership.
"""
import collections,copy,hashlib,json,sys,xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'rhythm')]
from score_mapping import align,read_notes
from source_assignment import assign,head_spans
from repair_octave import written_index
from ledger_pitch import read as ledger
from octave_lines import staff_lines
from source_alternating_clock import value,coupled_rails,VALUES
from source_clef_context import build as clef_context,at as clef_at
from xml_events import analyze
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
FIELDS=['part','measure','staff','voice','onset','duration','step','alter','octave','grace','chord']
def plan(image,primary,tokens,segmentation,unit,spans=()):
    gray=cv2.imread(str(image),0);root=ET.parse(primary).getroot();tt=json.loads(Path(tokens).read_text());notes,reject=align(root,tt)
    if reject:raise ValueError('Exact untouched model/token replay required')
    if len(root.findall('part'))!=1 or root.findtext('part/measure/attributes/staves')!='2':return {'proposals':[],'review':[],'reference_used':False}
    context=clef_context(gray,segmentation,tt);assigned,_=assign(notes,segmentation,spans,gray,2,{1:0},written_index);owned=collections.defaultdict(list)
    for i,a in assigned.items():owned[a['head_id']].append(i)
    options={};review=[]
    for ordinal,n in enumerate(notes):
        if ordinal in assigned or n['grace']or n['node'].find('time-modification')is not None:continue
        point=n['token'].get('image_coordinates')
        if not point:continue
        x,y=point;centers=[(sum(float(np.mean(staff_lines(segmentation['staffs'][k],x)))for k in [si,si+1])/2,si)for si in range(0,len(segmentation['staffs'])-1,2)]
        if not centers:continue
        center,pair=min(centers,key=lambda v:abs(v[0]-y));possible=[]
        for si in [pair,pair+1]:
            physical=str(si%2+1)
            if physical==n['staff']:continue
            for hid,h in enumerate(segmentation['heads']):
                hx,hy=h['center'];ys=staff_lines(segmentation['staffs'][si],hx);u=float(np.mean(np.diff(ys)))
                if hid in owned or abs(hx-x)>2*u or not ys[0]-3*u<hy<ys[-1]+3*u:continue
                actual=clef_at(context,si,hx)
                if actual is None:continue
                clef,cp=actual
                if clef[2]!=0 or hx<=cp['box'][0]+cp['box'][2]+.2*u or head_spans(h['center'],si,spans):continue
                geo=ledger(h,segmentation['staffs'][si],clef,gray)
                if geo is None or geo['residual']>.25 or geo['index']!=n['octave']*7+'CDEFGAB'.index(n['step']):continue
                vv=value(gray,h,segmentation['staffs'][si],u)
                if vv is None or vv['beam_level']not in [1,2,3,4]or vv.get('flag')or vv['dots']:continue
                if VALUES[vv['type']]!=F(n['duration'])or vv['type']!=n['node'].findtext('type')or n['node'].findall('dot'):continue
                candidate={'ordinal':ordinal,'head_id':hid,'head':h,'staff_index':si,'x':hx,'value':vv};partners=[]
                for other,a in assigned.items():
                    q=notes[other]
                    if q['measure']!=n['measure']or a['staff_index']!=si or a['assignment_ambiguous']or a.get('reading_order_conflict')or len(owned[a['head_id']])!=1:continue
                    qx,qy=a['head']['center'];qc=clef_at(context,si,qx)
                    if qc is None or qc[0]!=clef:continue
                    qgeo=ledger(a['head'],segmentation['staffs'][si],clef,gray);qv=value(gray,a['head'],segmentation['staffs'][si],u)
                    if qgeo is None or qgeo['residual']>.25 or qgeo['index']!=q['octave']*7+'CDEFGAB'.index(q['step'])or qv is None:continue
                    if (qv['type'],qv['dots'],qv['up'],qv['beam_level'])!=(vv['type'],vv['dots'],vv['up'],vv['beam_level']):continue
                    partner={'ordinal':other,'head_id':a['head_id'],'head':a['head'],'staff_index':si,'x':qx,'value':qv};rails,covered=coupled_rails(gray,[candidate,partner],u)
                    if covered!={ordinal,other}or len(rails)!=1:continue
                    # Written duration and source x order must agree with the
                    # candidate's current timing; this step never reschedules.
                    first,second=sorted([(n,hx),(q,qx)],key=lambda v:v[1])
                    if F(second[0]['onset'])!=F(first[0]['onset'])+F(first[0]['duration']):continue
                    partners.append({'ordinal':other,'token_index':q['token']['token_index'],'head_id':a['head_id'],'geometry':qgeo,'value':qv,'source_rail':rails[0]})
                if len(partners)!=1:continue
                possible.append({'ordinal':ordinal,'measure':n['measure'],'source_token_index':n['token']['token_index'],'old_staff':n['staff'],'new_staff':physical,'baseline_identity':{k:n[k]for k in FIELDS},'baseline_type':n['node'].findtext('type'),'baseline_dots':len(n['node'].findall('dot')),'actual_head_id':hid,'actual_head':h,'source_staff_index':si,'source_clef':cp,'actual_pitch_geometry':geo,'actual_written_value':vv,'source_partner':partners[0],'source_dx_spaces':abs(hx-x)/u,'source_note_not_previously_owned':True,'changes_pitch_time_or_inventory':False})
        if possible:options[ordinal]=possible
    contested=collections.Counter(p['actual_head_id']for choices in options.values()for p in choices);proposals=[]
    for ordinal,choices in options.items():
        if len(choices)!=1 or contested[choices[0]['actual_head_id']]!=1:review.append({'ordinal':ordinal,'reason':'nonunique_global_alternate_staff_ownership'});continue
        proposals.append(choices[0])
    return {'proposals':proposals,'review':review,'clef_context':context,'source_inputs':[{'path':str(p),'sha256':sha(p)}for p in [Path(image),Path(primary),Path(tokens)]],'source_primary':str(primary),'reference_used':False,'recognized_pitches_and_onsets_not_modified':True}
def apply(plan,candidate,target):
    candidate,target=Path(candidate),Path(target);root=ET.parse(candidate).getroot();current=read_notes(root);baseline=read_notes(ET.parse(plan['source_primary']).getroot());changes=[];withheld=[]
    for item in plan.get('source_inputs',[]):assert sha(item['path'])==item['sha256'],'Source input changed'
    for proposal in plan['proposals']:
        signature=lambda n:tuple(n[k]for k in FIELDS)+(n['node'].findtext('type'),len(n['node'].findall('dot')))
        expected=[n for n in baseline if n['measure']==proposal['measure']];actual=[n for n in current if n['measure']==proposal['measure']];voices={n['voice']for n in expected}
        if collections.Counter(map(signature,expected))!=collections.Counter(map(signature,actual))or any([signature(n)for n in expected if n['voice']==voice]!=[signature(n)for n in actual if n['voice']==voice]for voice in voices):
            withheld.append({'ordinal':proposal['ordinal'],'reason':'current_measure_note_inventory_or_order_changed'});continue
        identity=proposal['baseline_identity'];matches=[n for n in current if all(n[k]==identity[k]for k in FIELDS)and n['node'].findtext('type')==proposal['baseline_type']and len(n['node'].findall('dot'))==proposal['baseline_dots']]
        if len(matches)!=1:withheld.append({'ordinal':proposal['ordinal'],'reason':'current_note_identity_not_unique_or_changed'});continue
        n=matches[0];n['node'].find('staff').text=proposal['new_staff'];changes.append({'ordinal':proposal['ordinal'],'measure':proposal['measure'],'old_staff':proposal['old_staff'],'new_staff':proposal['new_staff'],'pitch':[n['step'],n['alter'],n['octave']],'onset':n['onset'],'duration':n['duration']})
    if not changes:target.write_bytes(candidate.read_bytes())
    else:ET.ElementTree(root).write(target,encoding='utf-8',xml_declaration=True)
    before,after=analyze(candidate)[1],analyze(target)[1];assert len(before)==len(after);assert [{k:v for k,v in e.items()if k!='staff'}for e in before]==[{k:v for k,v in e.items()if k!='staff'}for e in after]
    return {'changes':changes,'withheld':withheld,'all_pitch_time_written_value_and_expression_fields_unchanged':True,'candidate_sha256':sha(target),'reference_used':False}
if __name__=='__main__':
    run=ROOT/'round36/entrypoint-final';case=run/'baseline/page-04';folder=run/'page-04';p=plan(case/'source.png',case/'source.musicxml',case/'tokens.json',json.loads((folder/'augmented-segmentation.json').read_text()),json.loads((folder/'beam-graph.json').read_text())['unit']);OUT=ROOT/'round37';(OUT/'physical-staff-plan.json').write_text(json.dumps(p,indent=2));r=apply(p,folder/'source.candidate.musicxml',OUT/'page4-physical-staff-development.musicxml');(OUT/'physical-staff-export-audit.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
