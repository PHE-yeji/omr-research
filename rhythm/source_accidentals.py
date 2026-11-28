"""Repair ordinary-note accidentals only with two independent pixel readers.

One-to-one source-head mapping retains every XML event. A small scan CNN and
generic-font glyph-shape comparison must agree on an actual isolated glyph;
no 'none' prediction removes an accidental. Printed cancellation prefixes
are distinct glyphs and the rightmost supported alteration controls pitch.
"""
import collections,hashlib,json,sys,xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'accidental-cnn'),str(ROOT.parent/'optimal-omr/scripts')]
from glyph_reader import GlyphReader,ALTERS
from score_mapping import align,read_notes
from source_assignment import assign
from repair_octave import written_index
from octave_lines import staff_lines
from accidental_shapes import candidates
from normalize_musicxml import normalize
from xml_events import analyze

def plan(image,primary,tokens,segmentation,glyph_model,exclude_measures=()):
    gray=cv2.imread(str(image),0);root=ET.parse(primary).getroot()
    notes,rejected=align(root,json.loads(Path(tokens).read_text()))
    if rejected:raise ValueError('Unverified note provenance prevents accidental repair')
    xml_indices={id(n['node']):i for i,n in enumerate(read_notes(root))}
    per_system=sum(int(p.findtext('measure/attributes/staves','1'))for p in root.findall('part'))
    offsets={};offset=0
    for pi,p in enumerate(root.findall('part'),1):offsets[pi]=offset;offset+=int(p.findtext('measure/attributes/staves','1'))
    assignments,contexts=assign(notes,segmentation,[],gray,per_system,offsets,written_index)
    eligible=[ni for ni in sorted(assignments)if notes[ni]['measure']not in set(exclude_measures)]
    left={};units={};reader=GlyphReader(glyph_model);classified={};evidence=[];review=[]
    # Each staff can have its own scan scale. Do not mix windows across pages.
    for si in sorted({assignments[ni]['staff_index']for ni in eligible}):
        group=[ni for ni in eligible if assignments[ni]['staff_index']==si]
        ordered=sorted(group,key=lambda ni:assignments[ni]['head']['center'][0])
        for ni in ordered:
            a=assignments[ni];x,y=a['head']['center'];ys=staff_lines(segmentation['staffs'][si],x);unit=(ys[-1]-ys[0])/4;units[ni]=unit
            previous=[assignments[j]['head']['center'][0]for j in ordered if assignments[j]['head']['center'][0]<x-.7*unit]
            if previous:left[ni]=max(previous)-.15*unit
        heads=[assignments[ni]['head']for ni in group];unit=sum(units[ni]for ni in group)/len(group)
        values=reader.read(gray,heads,unit,{i:left[ni]for i,ni in enumerate(group)if ni in left})
        classified.update({ni:values[i]for i,ni in enumerate(group)})
    for ni in eligible:
        n=notes[ni];a=assignments[ni];v=classified[ni];unit=units[ni]
        if a.get('assignment_ambiguous')or a.get('reading_order_conflict'):continue
        if v['kind']in ['none','unknown']:continue
        cc=candidates(gray,a['head']['center'],unit,left.get(ni))
        accepted=[c for c in cc if c['classification']['distance']<.6 and c['classification']['margin']>.6 and .2<c['head_gap_units']<2.5]
        if not accepted:
            if v['alter']!=n['alter']:review.append({'note_ordinal':ni,'measure':n['measure'],'reason':'cnn_conflict_without_independent_source_shape','proposed':v['kind']})
            continue
        accepted.sort(key=lambda c:c['box'][0]+c['box'][2]);right=accepted[-1];kind=right['classification']['kind']
        if kind!=v['kind']:
            review.append({'note_ordinal':ni,'measure':n['measure'],'reason':'source_shape_and_scan_classifier_disagree','shape':kind,'cnn':v['kind']});continue
        # Multiple glyphs may be the explicit cancellation followed by a new
        # alteration. An unrelated previous accidental cannot be a prefix.
        others=accepted[:-1];prefix=[]
        if others:
            if len(others)!=1 or others[0]['classification']['kind']!='natural' or kind=='natural':continue
            before=others[0];gap=right['box'][0]-(before['box'][0]+before['box'][2])
            if not -.1*unit<=gap<=.6*unit:continue
            prefix=[before]
        evidence.append({'note_ordinal':ni,'xml_note_index':xml_indices[id(n['node'])],'part':n['part'],'measure':n['measure'],'staff':n['staff'],'voice':n['voice'],
           'onset':n['onset'],'step':n['step'],'octave':n['octave'],'head_id':a['head_id'],'head_center':a['head']['center'],
           'assignment_margin':a['assignment_margin'],'original_alter':n['alter'],'source_alter':ALTERS[kind],
           'kind':kind,'glyph':right,'cancellation_prefix_glyphs':prefix,'scan_classifier':v,'unit':unit,
           'basis':'independent_generic_font_shape_and_actual_scan_classifier_agree'})
    # One physical glyph may alter one written pitch. Adjacent chord notes
    # compete by the actual glyph's baseline, independently of decoder alter.
    owned=[]
    for e in sorted(evidence,key=lambda e:(e['glyph']['pitch_residual_units'],e['glyph']['head_gap_units'])):
        x,y,w,h=e['glyph']['box'];collision=False
        for o in owned:
            ox,oy,ow,oh=o['glyph']['box'];inter=max(0,min(x+w,ox+ow)-max(x,ox))*max(0,min(y+h,oy+oh)-max(y,oy))
            if inter>.6*min(w*h,ow*oh):collision=True;break
        if not collision:owned.append(e)
    explicit={e['note_ordinal']:e for e in owned};changes=[];state={};position={}
    # Work in musical time, across voices; staff/step/register and measure
    # boundaries retain their own state. A visible new sign cancels a carry.
    for ni in sorted(range(len(notes)),key=lambda i:(notes[i]['part'],notes[i]['measure'],Fraction(notes[i]['onset']),i)):
        n=notes[ni];loc=(n['part'],n['measure'],n['staff'],n['step'],n['octave']);e=explicit.get(ni)
        if n['measure']in set(exclude_measures):continue
        if e is not None:
            if e['source_alter']!=n['alter']:
                changes.append({**e,'new_alter':e['source_alter'],'reason':'explicit_source_accidental'})
                state[loc]=e
            else:state.pop(loc,None)
        elif loc in state and not n['grace']:
            v=classified.get(ni)
            if v is not None and v['kind']=='none':
                origin=state[loc]
                if n['alter']!=origin['source_alter']:
                    changes.append({'note_ordinal':ni,'xml_note_index':xml_indices[id(n['node'])],'part':n['part'],'measure':n['measure'],'staff':n['staff'],
                       'voice':n['voice'],'onset':n['onset'],'step':n['step'],'octave':n['octave'],'original_alter':n['alter'],
                       'new_alter':origin['source_alter'],'reason':'same_measure_source_accidental_state',
                       'source_explicit_note_ordinal':origin['note_ordinal'],'scan_classifier':v})
            else:
                state.pop(loc,None);review.append({'note_ordinal':ni,'measure':n['measure'],'reason':'unresolved_visible_glyph_stops_accidental_state_repair'})
    return {'source':str(image),'primary':str(primary),'eligible_matched_notes':len(eligible),'total_baseline_pitched_notes':len(notes),
      'excluded_reconstructed_measures':sorted(set(exclude_measures)),'source_glyph_evidence':sorted(owned,key=lambda e:e['note_ordinal']),
      'changes':changes,'review':review,'reference_used':False,'timing_and_note_count_must_be_preserved':True,
      'arbitrary_accidental_accuracy_verified':False,'automatic_publication_approved':False}

def apply(plan,candidate,output):
    root=ET.parse(candidate).getroot();notes=read_notes(root);primary=read_notes(ET.parse(plan['primary']).getroot())
    index=collections.defaultdict(list)
    for n in notes:
        key=tuple(n[k]for k in ['part','measure','staff','voice','onset','step','octave','grace','chord'])
        index[key].append(n)
    applied=[]
    for change in plan['changes']:
        n=primary[change['xml_note_index']];key=tuple(n[k]for k in ['part','measure','staff','voice','onset','step','octave','grace','chord'])
        matches=index[key]
        if len(matches)!=1:raise ValueError('Ambiguous candidate note identity for accidental repair')
        target=matches[0]
        if target['alter']!=change['original_alter']:raise ValueError('Candidate pitch changed before source accidental repair')
        node=target['node'];pitch=node.find('pitch');alter=pitch.find('alter')
        if alter is None:alter=ET.SubElement(pitch,'alter')
        alter.text=str(change['new_alter'])
        for sign in node.findall('accidental'):node.remove(sign)
        ET.SubElement(node,'accidental').text={-2:'flat-flat',-1:'flat',0:'natural',1:'sharp',2:'double-sharp'}[change['new_alter']]
        applied.append(change)
    _,before=analyze(candidate);raw=Path(output).with_suffix('.accidentals-raw.musicxml')
    ET.ElementTree(root).write(raw,encoding='utf-8',xml_declaration=True);normalize(raw,output);raw.unlink()
    _,after=analyze(output)
    invariant=lambda events:[{k:v for k,v in e.items()if k not in ['alter','accidental']}for e in events]
    assert invariant(before)==invariant(after)
    assert sum(a['alter']!=b['alter']for a,b in zip(before,after))==len(applied)
    audit={**plan,'applied_changes':len(applied),'candidate_sha256':hashlib.sha256(Path(output).read_bytes()).hexdigest(),
           'note_count_pitch_steps_octaves_and_rhythm_preserved':True}
    Path(output).with_suffix('.source-accidentals-audit.json').write_text(json.dumps(audit,indent=2))
    return audit
