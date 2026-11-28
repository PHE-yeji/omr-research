"""Transfer complete, source-proved octave transactions into current output.

Uses the existing detector and atomic gate. Only actual disproved tiny beam
fragments may leave the unassigned-head veto; all other gate checks stay.
"""
import collections,copy,json,sys,tempfile,xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'rhythm'),str(ROOT.parent/'optimal-omr/scripts')]
from repair_octave import repair
from atomic_octave import publish
from score_mapping import read_notes
from normalize_musicxml import normalize
from source_beam_corner_evidence import read as beam_fragment
from source_clock import head_ink
def plan(image,primary,tokens,segmentation):
    gray=cv2.imread(str(image),0)
    with tempfile.TemporaryDirectory(prefix='source-octave-')as temp:
        folder=Path(temp);audit=repair(Path(image),Path(primary),Path(tokens),segmentation,folder/'provisional.musicxml');filtered=copy.deepcopy(audit);false=[];remaining=[];old=read_notes(ET.parse(primary).getroot())
        for un in audit.get('unassigned_span_heads',[]):
            span=audit['spans'][un['span_index']];si=span['staff_index'];clefs={tuple(old[d['xml_note_index']]['clef'])for d in audit['decisions']if d['span_index']==un['span_index']and old[d['xml_note_index']]['clef']is not None}
            evidence=None if len(clefs)!=1 else beam_fragment(gray,segmentation['heads'][un['head_id']],segmentation['staffs'][si],next(iter(clefs)),span['unit'])
            if evidence:false.append({**un,'source_non_head_evidence':evidence})
            else:remaining.append(un)
        filtered['unassigned_span_heads']=remaining;pub=publish(Path(primary),folder/'provisional.musicxml',filtered,folder/'accepted.musicxml')
    accepted=[];source_rejections=[]
    for tr in pub['transactions']:
        if not tr['accepted']:continue
        decisions=[d for d in audit['decisions']if d['span_index']in tr['span_indices']];rows=[];valid_source=True
        for d in decisions:
            n=old[d['xml_note_index']];unit=audit['spans'][d['span_index']]['unit'];h=segmentation['heads'][d['head_id']];proof=head_ink(gray,{'head':h},unit)
            if not proof['accepted']:valid_source=False;break
            rows.append({'original_identity':{k:n[k]for k in ['part','measure','staff','voice','onset','duration','grace','chord','step','alter','octave']},'new_octave':d.get('new_octave',n['octave']),'head_id':d.get('head_id'),'source_decision':d,'actual_source_head_ink':proof})
        if not valid_source:source_rejections.append({'span_indices':tr['span_indices'],'reason':'source_head_ink_missing; cached geometry cannot authorize octave'});continue
        if any(r['new_octave']!=r['original_identity']['octave']for r in rows):accepted.append({'span_indices':tr['span_indices'],'notes':rows,'source_spans':[audit['spans'][i]for i in tr['span_indices']]})
    pub.pop('candidate',None);pub.pop('published',None)
    return {'transactions':accepted,'publication_audit':pub,'source_rejections':source_rejections,'disproved_beam_fragments':false,'still_unassigned_source_heads':remaining,'source_octave_audit':audit,'reference_used':False,'whole_span_atomic_gate_preserved':True}
def apply(p,candidate,output):
    root=ET.parse(candidate).getroot();nn=read_notes(root);changes=[];not_applied=[];notation_scopes=[]
    fields=['part','measure','staff','voice','onset','duration','grace','chord','step','alter'];key=lambda n:tuple(n[k]for k in fields);lookup=collections.defaultdict(list)
    for n in nn:lookup[key(n)].append(n)
    for tx in p['transactions']:
        bound=[];valid=True
        for row in tx['notes']:
            old=row['original_identity'];matches=lookup[key(old)]
            if len(matches)!=1 or matches[0]['octave']not in [old['octave'],row['new_octave']]:valid=False;break
            bound.append((row,matches[0]))
        if not valid:not_applied.append({'span_indices':tx['span_indices'],'reason':'current_candidate_note_identity_or_octave_conflicts; complete transaction withheld'});continue
        # An existing octave directive already owns its written layout.
        # Reconcile it explicitly instead of stacking another source shift.
        candidate_measures={n['measure']for row,n in bound};part_number=bound[0][1]['part'];staff=bound[0][1]['staff'];part=root.findall('part')[part_number-1]
        prefix='omr-source-octave-'+str(part_number)+'-'+'-'.join(map(str,tx['span_indices']))
        existing=[d for mi,m in enumerate(part.findall('measure'),1)if min(candidate_measures)<=mi<=max(candidate_measures)for d in m.findall('direction')if d.find('direction-type/octave-shift')is not None and d.findtext('staff','1')==staff]
        if existing and not all(d.get('id','').startswith(prefix)for d in existing):
            not_applied.append({'span_indices':tx['span_indices'],'reason':'existing_octave_layout_ownership_requires_reconciliation'});continue
        needs_change=any(n['octave']!=row['new_octave']for row,n in bound)
        if needs_change and not existing:
            # Emit the real scope at each source system segment, after all
            # identities are confirmed. Pitch remains sounding MusicXML.
            for spanid,span in zip(tx['span_indices'],tx['source_spans']):
                scoped=[(row,n)for row,n in bound if row['source_decision']['span_index']==spanid]
                scoped.sort(key=lambda rn:(rn[1]['measure'],Fraction(rn[1]['onset'])))
                first,last=scoped[0][1],scoped[-1][1];m1=part.findall('measure')[first['measure']-1];m2=part.findall('measure')[last['measure']-1]
                start=ET.Element('direction',{'placement':'above'if span['direction']==1 else'below','id':prefix+'-'+str(spanid)+'-start'});dt=ET.SubElement(start,'direction-type');ET.SubElement(dt,'octave-shift',{'type':'down'if span['direction']==1 else'up','size':'8','number':staff});ET.SubElement(start,'staff').text=staff
                stop=ET.Element('direction',{'placement':'above'if span['direction']==1 else'below','id':prefix+'-'+str(spanid)+'-stop'});dt=ET.SubElement(stop,'direction-type');ET.SubElement(dt,'octave-shift',{'type':'stop','size':'8','number':staff});ET.SubElement(stop,'staff').text=staff
                begin=first['node'];end=last['node'];sameattack=[n['node']for n in nn if(n['part'],n['measure'],n['staff'],n['voice'],n['onset'])==(last['part'],last['measure'],last['staff'],last['voice'],last['onset'])];end=max(sameattack,key=lambda n:list(m2).index(n));m1.insert(list(m1).index(begin),start);m2.insert(list(m2).index(end)+1,stop);notation_scopes.append({'span_index':spanid,'staff':staff,'start_measure':first['measure'],'start_onset':first['onset'],'end_measure':last['measure'],'last_note_onset':last['onset'],'source_notation_not_fixed_performance_time':True})
        for row,n in bound:
            if n['octave']==row['new_octave']:continue
            n['node'].find('pitch/octave').text=str(row['new_octave']);changes.append({'part':n['part'],'measure':n['measure'],'staff':n['staff'],'onset':n['onset'],'pitch_before':[n['step'],n['alter'],n['octave']],'new_octave':row['new_octave'],'head_id':row['head_id'],'span_indices':tx['span_indices']});n['octave']=row['new_octave']
    # Input notes are already ordered by the preceding pipeline. Only pitch
    # text and newly ordered direction nodes changed here. Running the global
    # normalizer again would invent accidental glyphs after octave changes.
    if changes:ET.ElementTree(root).write(output,encoding='utf-8',xml_declaration=True)
    else:Path(output).write_bytes(Path(candidate).read_bytes())
    return {'changes':changes,'not_applied':not_applied,'closed_source_octave_notation_scopes':notation_scopes,'reference_used':False,'complete_span_transactions':True}
