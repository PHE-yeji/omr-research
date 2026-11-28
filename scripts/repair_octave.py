"""Evidence-based octave correction over closed and linked long octave spans."""
import argparse,json,sys
import xml.etree.ElementTree as ET
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/'optimal-omr/scripts'))
from normalize_musicxml import normalize
from xml_events import analyze
from octave_lines import detect,staff_lines
from score_mapping import align,read_notes
from source_assignment import assign,head_spans

def diatonic(step,octave):return octave*7+'CDEFGAB'.index(step)

def written_index(head,staff,clef,gray):
    if clef is None:return None
    sign,line,octave_change=clef
    reference={'G':diatonic('G',4),'F':diatonic('F',3),'C':diatonic('C',4)}.get(sign)
    if reference is None:return None
    x,y=head['center'];ys=staff_lines(staff,x);unit=(ys[-1]-ys[0])/4
    refined=[]
    for line_y in ys:
        xa=max(0,round(x-5*unit));xb=min(gray.shape[1],round(x+5*unit))
        ya=max(0,round(line_y-.5*unit));yb=min(gray.shape[0],round(line_y+.5*unit)+1)
        projection=np.sum(gray[ya:yb,xa:xb]<110,axis=1)
        strong=np.flatnonzero(projection>=max(projection)*.85)
        refined.append(float(ya+np.mean(strong)))
    fit=np.polyfit(np.arange(5),refined,1)
    if .8*unit<float(fit[0])<1.2*unit:
        unit=float(fit[0]);ys=[float(np.polyval(fit,j)) for j in range(5)]
    raw=(ys[-1]-y)/(unit/2)
    # Clef-octave-change already changes the sounding reference of the staff;
    # avoid treating an octave clef as an additional printed octave line.
    value=reference-2*(line-1)+7*octave_change+round(raw)
    return value,abs(raw-round(raw)),reference-2*(line-1)+7*octave_change+raw

def repair(image,primary,tokens,segmentation,output):
    root=ET.parse(primary).getroot()
    gray=cv2.imread(str(image),0)
    staves_per_system=sum(int(p.findtext('measure/attributes/staves','1')) for p in root.findall('part'))
    spans=detect(image,segmentation,staves_per_system)
    notes,rejected=align(root,json.loads(tokens.read_text()))
    xml_note_indices={id(n['node']):i for i,n in enumerate(read_notes(root))}
    decisions=[];changed=[]
    part_offsets={};offset=0
    for pi,part in enumerate(root.findall('part'),1):
        part_offsets[pi]=offset
        offset+=int(part.findtext('measure/attributes/staves','1'))
    assignments,source_contexts=assign(notes,segmentation,spans,gray,staves_per_system,part_offsets,written_index)
    def span_ids(point,note):
        if point is None:return ()
        x,y=point;ids=[]
        for si,span in enumerate(spans):
            if not span['confirmed']:continue
            if span['staff_index']%staves_per_system!=part_offsets[note['part']]+int(note['staff'])-1:continue
            unit=span['unit']
            if not span['x_start']-.5*unit<=x<=span['x_end']+.35*unit:continue
            sy=staff_lines(segmentation['staffs'][span['staff_index']],x)
            line_y=span['slope']*x+span['intercept']
            inside=(line_y+.3*unit<y<sy[-1]+3*unit) if span['direction']==1 else (sy[0]-3*unit<y<line_y-.3*unit)
            if inside:ids.append(si)
        return tuple(ids)
    identities={}
    for note in notes:
        key=tuple(note[k] for k in ['part','measure','staff','step','alter','octave','grace'])
        identities.setdefault(key,set()).add(span_ids(note['token'].get('image_coordinates'),note))
    # Only a confirmed full span can trigger pitch changes. Review records
    # retain open/ambiguous spans and failed note/source matching separately.
    for ordinal,note in enumerate(notes):
        point=note['token'].get('image_coordinates')
        if point is None:continue
        x,y=point
        assignment=assignments.get(ordinal)
        possible=[spans[i] for i in (assignment['span_indices'] if assignment is not None else span_ids(point,note))]
        if len(possible)!=1:continue
        span=possible[0];span_index=spans.index(span);unit=span['unit'];staff=segmentation['staffs'][span['staff_index']]
        record={'part':note['part'],'measure':note['measure'],'staff':note['staff'],'voice':note['voice'],
                'ordinal':ordinal,'token_index':note['token']['token_index'],'onset':note['onset'],
                'span_index':span_index,'source_coordinates':point,
                'xml_note_index':xml_note_indices[id(note['node'])],
                'pitch':[note['step'],note['alter'],note['octave']],'span_staff_index':span['staff_index'],
                'alignment':note['alignment'],'applied':False}
        decisions.append(record)
        if assignment is None:
            record['reason']='no_written_pitch_head_evidence';continue
        index=assignment['written_index'];head=assignment['head'];residual=assignment['geometry_residual']
        predicted=diatonic(note['step'],note['octave'])
        record.update(head_center=head['center'],head_id=assignment['head_id'],written_index=index,geometry_residual=residual,
                      assignment_margin=assignment['assignment_margin'],assignment_cost=assignment['cost'])
        if assignment['assignment_ambiguous']:
            record['reason']='ambiguous_global_source_assignment';continue
        if assignment.get('reading_order_conflict'):
            record['reason']='source_assignment_reverses_reading_order';continue
        if predicted==index+7*span['octaves']:
            record['reason']='already_at_sounding_octave';continue
        identity_key=tuple(note[k] for k in ['part','measure','staff','step','alter','octave','grace'])
        uniform=len(identities[identity_key])==1
        exact=note['alignment'] in ['exact_sequence','verified_generator_replay']
        if not exact and not uniform:
            # Repeated identical notes whose token order differs may straddle
            # a span boundary. Do not guess their identities from a multiset.
            record['reason']='nonsequential_alignment_requires_review';continue
        if not exact:record['alignment']='uniform_span_membership_for_identical_notes'
        node=note['node'].find('pitch/octave')
        node.text=str(note['octave']+span['octaves'])
        record.update(applied=True,reason='explicit_octave_span_and_matching_written_notehead',
                      new_octave=int(node.text))
        changed.append(record)
    output.parent.mkdir(parents=True,exist_ok=True)
    raw=output.with_suffix('.raw.musicxml');ET.ElementTree(root).write(raw,encoding='utf-8',xml_declaration=True)
    normalize(raw,output);raw.unlink()
    _,before=analyze(primary);_,after=analyze(output)
    assert len(before)==len(after)
    differences=[]
    for i,(a,b) in enumerate(zip(before,after)):
        diff={k:[a[k],b[k]] for k in a if a[k]!=b[k] and k!='accidental'}
        if diff:
            assert set(diff)=={'octave'},diff
            differences.append({'event_index':i,'change':diff})
    assert len(differences)==len(changed)
    covered={a['head_id'] for a in assignments.values()}
    unassigned_heads=[]
    for si,span in enumerate(spans):
        if not span['confirmed']:continue
        for hi,h in enumerate(segmentation['heads']):
            if hi in covered or si not in head_spans(h['center'],span['staff_index'],spans):continue
            sy=staff_lines(segmentation['staffs'][span['staff_index']],h['center'][0]);y=h['center'][1]
            if span['direction']==1 and y>sy[-1]+3*span['unit']:continue
            if span['direction']==-1 and y<sy[0]-3*span['unit']:continue
            unassigned_heads.append({'span_index':si,'head_id':hi,'head_center':h['center']})
    result={'spans':spans,'decisions':decisions,'modified_notes':len(changed),'changes':differences,
            'unassigned_span_heads':unassigned_heads,
            'source_assignments':[{'ordinal':ni,'xml_note_index':xml_note_indices[id(notes[ni]['node'])],
                                   'part':notes[ni]['part'],'measure':notes[ni]['measure'],'staff':notes[ni]['staff'],
                                   'token_index':notes[ni]['token']['token_index'],
                                   **{k:v for k,v in a.items() if k!='head'},'head_center':a['head']['center']}
                                  for ni,a in assignments.items()],
            'alignment_rejections':rejected,'reference_used':False,'onsets_durations_and_note_count_preserved':True}
    output.with_suffix('.octave-audit.json').write_text(json.dumps(result,indent=2))
    return result

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('case',type=Path);parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    result=repair(args.case/'source.png',args.case/'final.musicxml',args.case/'tokens.json',
                  json.loads((args.case/'segmentation.json').read_text()),args.out)
    print(json.dumps({'spans':len(result['spans']),'modified_notes':result['modified_notes'],
                      'decisions':{reason:sum(d['reason']==reason for d in result['decisions']) for reason in set(d['reason'] for d in result['decisions'])}}))
