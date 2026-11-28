"""Source-supported tie conversion at verified complete PDF page boundaries.

Only adjacent, equal-pitch events in the same staff/voice can be proposed.
Both existing slur endpoints must independently bind to unchanged generator
identities, real source heads, clef/key/pitch evidence and measured open arcs.
"""
import collections,copy,hashlib,json,sys,xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT.parent/'optimal-omr/scripts')]
from source_meter_context import validate_sources
from source_temporal_notes import read as temporal
from score_mapping import align
from source_assignment import assign
from repair_octave import written_index
from source_small_clef_context import build as clefs,at
from source_ledger_head_shapes import read as shapes
from source_legacy_header_key import read as header_key
from ledger_pitch import read as ledger
from octave_lines import staff_lines
from source_paired_clock import physical_bars
from source_actual_rests import events as rests
from source_counterstem_export import semantic
from normalize_musicxml import key_alter
from source_open_tie_curve import read as curve
from source_tie_sign_exclusion import read as sign_exclusion
from homr_xml_boundaries import repair_tree
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
FIELDS=['part','measure','staff','voice','onset','duration','step','alter','octave','grace','chord']
IDENTITY=[k for k in FIELDS if k not in ['part','measure']]
def identity(n):return {k:n[k]for k in FIELDS}
def slurs(n,kind):return n['node'].findall("notations/slur[@type='%s']"%kind)

def measure_lengths(root):
    lengths=[];meter=None
    for m in root.findall('part/measure'):
        for t in m.findall('attributes/time'):
            if t.find('senza-misura')is not None or not t.findtext('beats','').isdigit()or not t.findtext('beat-type','').isdigit():meter=None
            else:meter=F(int(t.findtext('beats'))*4,int(t.findtext('beat-type')))
        lengths.append(meter)
    return lengths

def temporal_pair(prev,nxt,start,stop):
    if any(n['grace']or F(n['duration'])<=0 for n in [start,stop]):return False
    if any(start[k]!=stop[k]for k in ['part','staff','voice','step','alter','octave']):return False
    if start['measure']!=len(prev['root'].findall('part/measure'))or stop['measure']!=1 or F(stop['onset'])!=0:return False
    length=measure_lengths(prev['root'])[-1]
    if length is None or F(start['onset'])+F(start['duration'])!=length:return False
    key=(start['staff'],start['voice'])
    def events(page,mi):return [n for n in page['notes']+page['rests'][mi]if n.get('measure',mi)==mi and(n['staff'],n['voice'])==key]
    left=events(prev,start['measure']);right=events(nxt,1)
    if any(F(n['onset'])>F(start['onset'])or F(n['onset'])+F(n['duration'])>length for n in left):return False
    if any(F(n['onset'])<F(start['onset'])<F(n['onset'])+F(n['duration'])for n in left):return False
    if any(0<F(n['onset'])<F(stop['duration'])for n in right):return False
    if any(n['node'].find('rest')is not None and F(n['onset'])==F(endpoint['onset'])for endpoint,rr in [(start,left),(stop,right)]for n in rr):return False
    if any(n['grace']and F(n['onset'])==0 for n in right):return False
    for n,rows in [(start,left),(stop,right)]:
        duplicates=[r for r in rows if F(r['onset'])==F(n['onset'])and all(r.get(k)==n[k]for k in ['step','alter','octave'])]
        if len(duplicates)!=1:return False
        if len(slurs(n,'start'if n is start else'stop'))!=1:return False
        if n['node'].find("tie[@type='%s']"%('start'if n is start else'stop'))is not None or n['node'].find("notations/tied[@type='%s']"%('start'if n is start else'stop'))is not None:return False
    # Repeats, jumps, alternate endings and unmeasured notation need a separate
    # traversal proof; temporal adjacency alone is insufficient there.
    for m in [prev['root'].findall('part/measure')[-1],nxt['root'].findall('part/measure')[0]]:
        if m.findall('barline/repeat')or m.findall('barline/ending')or any(c.tag in ['segno','coda']for c in m.iter()):return False
        if any(k in ['dacapo','dalsegno','tocoda','fine']for s in m.findall('.//sound')for k in s.attrib):return False
    return True

def plan(pages,candidate):
    pages=copy.deepcopy(pages)
    for row in pages:row['xml_boundary_measure_map']={str(k):v for k,v in row['xml_boundary_measure_map'].items()}
    candidate=Path(candidate);document=validate_sources(pages);root=ET.parse(candidate).getroot()
    if len(root.findall('part'))!=1:return {'proposals':[],'review':[{'reason':'single_piano_part_required'}],'reference_used':False}
    pp=[];expected=None;inputs={candidate,Path(json.loads((Path(pages[0]['case']).parent/'manifest.json').read_text())['source'])};ordinal=0;measure_offset=0
    for row in pages:
        path=Path(row['candidate']);rr=ET.parse(path).getroot()
        if len(rr.findall('part'))!=1:raise AssertionError('Single piano part required')
        if expected is None:expected=copy.deepcopy(rr);expected.find('part')[:]=[]
        for m in rr.findall('part/measure'):
            n=copy.deepcopy(m);measure_offset+=1;n.set('number',str(measure_offset));expected.find('part').append(n)
        notes=temporal(rr);pp.append({'row':row,'root':rr,'notes':notes,'rests':rests(rr),'ordinal_offset':ordinal});ordinal+=len(notes);case=Path(row['case']);inputs|={path,case/'source.png',case/'source.musicxml',case/'tokens.json',case/'segmentation.json',case.parent/'manifest.json'}
    assert semantic(expected)==semantic(root),'Assembled candidate does not exactly match verified page candidates'
    proposals=[];review=[];cache={}
    def source(page,n,side):
        row=page['row'];case=Path(row['case']);key=row['page']
        if key not in cache:
            g=cv2.imread(str(case/'source.png'),0);seg=json.loads((case/'segmentation.json').read_text());tt=json.loads((case/'tokens.json').read_text());base,reject=align(ET.parse(case/'source.musicxml').getroot(),tt)
            if reject:return None,'generator_identity_not_exact'
            boundary=repair_tree(ET.parse(case/'source.musicxml').getroot(),homr_forward_repeat_convention=True)[1]['measure_maps'][1]
            if {str(k):v for k,v in boundary.items()}!=row['xml_boundary_measure_map']:return None,'page_measure_map_differs_from_owning_boundary_replay'
            assignments,_=assign(base,seg,[],g,2,{1:0},written_index);cache[key]=(g,seg,tt,base,assignments,clefs(g,seg,tt))
        g,seg,tt,base,assignments,context=cache[key];mapping=row['xml_boundary_measure_map'];options=[i for i,b in enumerate(base)if mapping.get(str(b['measure']))==n['measure']and all(b[k]==n[k]for k in IDENTITY)]
        if len(options)!=1:return None,'baseline_endpoint_identity_not_unique'
        bi=options[0];b=base[bi];a=assignments.get(bi)
        if b.get('alignment')!='verified_generator_replay' or len(slurs(b,side))!=1:return None,'exact_generator_endpoint_replay_required'
        if a is None or a['assignment_ambiguous']or a.get('reading_order_conflict')or a['inferred_existing_shift']!=0:return None,'source_head_ownership_not_unique'
        si=a['staff_index'];staff=seg['staffs'][si];head=a['head'];hx,hy=head['center'];ys=staff_lines(staff,hx);u=(ys[-1]-ys[0])/4
        if si%2!=int(n['staff'])-1 or(side=='start'and si//2!=(len(seg['staffs'])-1)//2)or(side=='stop'and si//2!=0):return None,'source_endpoint_not_at_adjacent_page_system'
        cp=at(context,si,hx);geo=None if cp is None else ledger(head,staff,cp[0],g)
        if geo is None or geo['residual']>.3 or geo['index']!=n['octave']*7+'CDEFGAB'.index(n['step']):return None,'independent_source_pitch_not_proved'
        fits=[s for s in shapes(g,head,staff,u)if s['accepted']and np.hypot(*(np.array(s['center'])-head['center']))<.35*u]
        if len(fits)!=1:return None,'positive_source_head_kind_not_unique'
        shape=fits[0];wanted='half'if b['node'].findtext('type')=='half'else'filled'
        if shape['kind']!=wanted or b['node'].findtext('type')not in ['half','quarter','eighth','16th','32nd','64th']:return None,'source_written_head_kind_conflict'
        arc=curve(g,head,staff,u,side)
        if not arc['accepted']:return None,'actual_source_open_arc_not_proved'
        left=min(p['source_lines'][0][0]for p in staff['points']);headers=[p for p in context['by_staff'][si]if p['accepted']and p['source_x']<left+6*u];kk=header_key(g,staff,headers[0],seg['heads'],u)if len(headers)==1 else None
        if kk is None or not kk['accepted']or n['alter']!=key_alter(n['step'],kk['fifths']):return None,'independent_key_pitch_context_not_proved'
        keys=[int(k.findtext('fifths'))for m in page['root'].findall('part/measure')[:n['measure']]for k in m.findall('attributes/key')if k.get('number',n['staff'])==n['staff']]
        if not keys or keys[-1]!=kk['fifths']:return None,'source_and_candidate_key_conflict'
        absent=sign_exclusion(g,head,staff,u,left)
        if absent is None or not absent['accepted']:return None,'source_accidental_slot_not_excluded'
        prior=[q for q in base if q['measure']==b['measure']and q['staff']==b['staff']and(q['step'],q['octave'])==(b['step'],b['octave'])and F(q['onset'])<F(b['onset'])]
        if any(q['alter']!=n['alter']for q in prior):return None,'earlier_same_pitch_accidental_context_not_proved'
        prior_proofs=[]
        for q in prior:
            qi=base.index(q);qa=assignments.get(qi)
            if qa is None or qa['assignment_ambiguous']or qa['staff_index']!=si or qa.get('reading_order_conflict'):return None,'earlier_same_pitch_source_ownership_not_proved'
            prior_clef=at(context,si,qa['head']['center'][0]);prior_geometry=None if prior_clef is None else ledger(qa['head'],staff,prior_clef[0],g)
            if prior_geometry is None or prior_geometry['residual']>.3 or prior_geometry['index']!=n['octave']*7+'CDEFGAB'.index(n['step']):return None,'earlier_same_pitch_independent_pitch_not_proved'
            prior_sign=sign_exclusion(g,qa['head'],staff,u,left)
            if prior_sign is None or not prior_sign['accepted']:return None,'earlier_same_pitch_actual_sign_not_excluded'
            prior_proofs.append({'baseline_ordinal':qi,'source_identity':identity(q),'assignment':qa,'independent_source_clef':prior_clef[1],'source_pitch_geometry':prior_geometry,'sign_exclusion':prior_sign})
        if side=='start':
            pair=si//2*2;bars=physical_bars(g,seg['staffs'][pair],seg['staffs'][pair+1],hx,u);edges=[v for v in bars if abs(v['x']-arc['actual_staff_end'])<.7*u]
            if len(edges)!=1:return None,'physical_end_barline_not_unique'
            edge=edges[0]
        else:edge=None
        return {'page':row['page'],'page_ordinal':page['notes'].index(n),'baseline_ordinal':bi,'identity':identity(n),'baseline_identity':identity(b),'baseline_alignment':b['alignment'],'source_token':b['token'],'assignment':a,'independent_source_clef':cp[1],'source_pitch_geometry':geo,'source_head_shape':shape,'source_key':kk,'source_sign_exclusion':absent,'same_pitch_prior_context':[{k:q[k]for k in FIELDS}for q in prior],'source_prior_same_pitch_sign_proofs':prior_proofs,'source_arc':arc,'source_end_barline':edge,'reference_used':False},None
    for prev,nxt in zip(pp,pp[1:]):
        last=len(prev['root'].findall('part/measure'));starts=[n for n in prev['notes']if n['measure']==last and slurs(n,'start')];stops=[n for n in nxt['notes']if n['measure']==1 and slurs(n,'stop')]
        for n in starts:
            candidates=[m for m in stops if temporal_pair(prev,nxt,n,m)]
            if len(candidates)!=1:review.append({'pages':[prev['row']['page'],nxt['row']['page']],'start':identity(n),'reason':'same_voice_equal_pitch_temporal_successor_not_unique'});continue
            m=candidates[0];a,reason=source(prev,n,'start')
            if reason:review.append({'pages':[prev['row']['page'],nxt['row']['page']],'start':identity(n),'reason':reason});continue
            b,reason=source(nxt,m,'stop')
            if reason:review.append({'pages':[prev['row']['page'],nxt['row']['page']],'stop':identity(m),'reason':reason});continue
            if a['source_arc']['side']!=b['source_arc']['side']:review.append({'pages':[a['page'],b['page']],'reason':'source_arc_sides_disagree'});continue
            proposals.append({'start_ordinal':prev['ordinal_offset']+a['page_ordinal'],'stop_ordinal':nxt['ordinal_offset']+b['page_ordinal'],'start':a,'stop':b,'temporal_adjacent_same_staff_voice_pitch':True,'both_page_source_arcs_proved':True,'reference_used':False})
    return {'proposals':proposals,'review':review,'pages':pages,'document_identity':document,'candidate':str(candidate),'candidate_sha256':sha(candidate),'source_inputs':[{'path':str(p),'sha256':sha(p)}for p in sorted(inputs-{candidate})],'reference_used':False}
