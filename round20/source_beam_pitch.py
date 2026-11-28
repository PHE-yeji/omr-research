"""Prototype: use complete actual beams to disambiguate low-ledger pitches.

Geometric source ownership is independent of the decoder's pitch guess.
Only a fully mapped single stream, clear source heads/stems/rails, measured
ledger anchors and confirmed absence of a new accidental permit a change.
"""
import collections,copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT/'accidental-cnn'),str(ROOT.parent/'optimal-omr/scripts')]
from score_mapping import align,read_notes
from source_cadenza import tokens_with_context,key_alter
from octave_lines import staff_lines
from ledger_pitch import read as ledger
from source_assignment import head_spans
from parallel_source_tuplets import beam_evidence
from cue_beam_evidence import read as traced_beam_evidence
from glyph_reader import GlyphReader
from normalize_musicxml import normalize

def plan(image,primary,tokens,segmentation,beams,spans,glyph_model):
    gray=cv2.imread(str(image),0);root=ET.parse(primary).getroot();tt=json.loads(Path(tokens).read_text());notes,reject=align(root,tt)
    if reject:raise ValueError('Exact original source identities required')
    contexts=tokens_with_context(tt,segmentation['staffs']);context={c['token_index']:c for c in contexts if c['part']==1};u=beams['unit'];groups=[]
    for beam in beams['beams']:
        if beam['attack_count']<3 or any(len(a['head_ids'])!=1 for a in beam['attacks']):continue
        attacks=sorted(beam['attacks'],key=lambda a:a['stem_x']);ids=[a['head_ids'][0]for a in attacks]
        if len(ids)!=len(set(ids)):continue
        heads=[segmentation['heads'][hi]for hi in ids];xmin=min(h['center'][0]for h in heads);xmax=max(h['center'][0]for h in heads)
        possible=[]
        for ni,n in enumerate(notes):
            point=n['token']['image_coordinates'];c=context.get(n['token']['token_index'])
            if n['grace']or n['chord']or point is None or c is None or c['staff_index']is None:continue
            if not xmin-u<point[0]<xmax+u:continue
            # Each source head must have one unique nearby attention point.
            choices=sorted([(((h['center'][0]-point[0])/u)**2+.25*((h['center'][1]-point[1])/u)**2,j)for j,h in enumerate(heads)if abs(h['center'][0]-point[0])<1.15*u and abs(h['center'][1]-point[1])<4*u])
            if choices and (len(choices)==1 or choices[1][0]-choices[0][0]>.8):possible.append((choices[0][1],ni,n,c))
        byhead=collections.defaultdict(list)
        for j,ni,n,c in possible:byhead[j].append((ni,n,c))
        if set(byhead)!=set(range(len(ids)))or any(len(v)!=1 for v in byhead.values()):continue
        mapped=[byhead[j][0]for j in range(len(ids))]
        if len({(n['part'],n['measure'],n['staff'],n['voice'],c['staff_index'],n['clef'])for ni,n,c in mapped})!=1:continue
        if [n['token']['token_index']for ni,n,c in mapped]!=sorted(n['token']['token_index']for ni,n,c in mapped):continue
        decoded={};candidates=[];valid=True
        for hi,(ni,n,c),h in zip(ids,mapped,heads):
            geometry=ledger(h,segmentation['staffs'][c['staff_index']],n['clef'],gray)
            if geometry['residual']>.25:valid=False;break
            scope=head_spans(h['center'],c['staff_index'],spans)
            if len(scope)>1:valid=False;break
            shift=spans[scope[0]]['octaves']if scope else 0;index=geometry['index'];step='CDEFGAB'[index%7];octave=index//7+shift
            decoded[hi]=({'measure':n['measure']},{'center':h['center'],'geometry_residual':geometry['residual']})
            if (step,octave)!=(n['step'],n['octave']):
                if not geometry['evidence'].get('ledger_strokes'):valid=False;break
                candidates.append({'note_ordinal':ni,'head_id':hi,'source_token_index':n['token']['token_index'],'measure':n['measure'],'staff':n['staff'],'voice':n['voice'],'onset':n['onset'],
                  'old_pitch':[n['step'],n['alter'],n['octave']],'new_step':step,'new_octave':octave,'geometry':geometry,'center':h['center']})
        if not valid or not candidates:continue
        proof=beam_evidence(gray,beam,decoded,u)
        if proof is None:
            # The older local stripe window can miss an outer third rail.
            # Independently trace all parallel actual rails and their stems.
            traced=traced_beam_evidence(gray,beam,decoded,segmentation,u)
            if traced and traced['actual_parallel_rails']['count']==next(iter({a['physical_beam_count']for a in attacks})):proof=traced
        if proof is None:continue
        groups.append({'beam_id':beam['id'],'head_ids':ids,'proof':proof,'candidates':candidates})
    # Classifier sees the same scale but previous actual heads are masked out.
    boundaries={}
    for g in groups:
        for previous,hi in zip(g['head_ids'],g['head_ids'][1:]):boundaries[hi]=segmentation['heads'][previous]['center'][0]+.15*u
    classified=GlyphReader(glyph_model).read(gray,segmentation['heads'],u,boundaries)if groups else{}
    proposals=[]
    for g in groups:
        for p in g['candidates']:
            n=notes[p['note_ordinal']];v=classified[p['head_id']]
            if v['kind']!='none':continue
            keys=[int(k.text)for m in root.findall('part/measure')[:n['measure']]for k in m.findall('attributes/key/fifths')];fifths=keys[-1]if keys else 0
            alter=key_alter(p['new_step'],fifths)
            # An earlier written same-pitch non-key sign could persist; this
            # narrow rule leaves it unresolved instead of clearing it.
            earlier=[x for x in notes if x['measure']==n['measure']and x['staff']==n['staff']and x['step']==p['new_step']and x['octave']==p['new_octave']and x['token']['token_index']<n['token']['token_index']]
            if any(x['alter']!=alter for x in earlier):continue
            proposals.append({**p,'new_alter':alter,'beam_id':g['beam_id'],'actual_beam':g['proof'],'scan_absence_classifier':v,'reference_used':False})
    # Competing beams may support the same token only when their conclusion
    # agrees. A disagreement never wins by expected pitch or note count.
    chosen={}
    for p in proposals:
        ti=p['source_token_index'];old=chosen.get(ti)
        if old and (old['new_step'],old['new_alter'],old['new_octave'])!=(p['new_step'],p['new_alter'],p['new_octave']):chosen[ti]=None
        elif ti not in chosen:chosen[ti]=p
    return {'proposals':[p for p in chosen.values()if p is not None],'source':str(image),'primary':str(primary),'reference_used':False}

def apply(plan,candidate,output):
    root=ET.parse(candidate).getroot();primary=ET.parse(plan['primary']).getroot();old=read_notes(primary);new=read_notes(root);changes=[]
    def key(n):return tuple(n[k]for k in ['part','measure','staff','voice','onset','duration','grace','chord','step','alter','octave'])
    current=collections.defaultdict(list)
    for n in new:current[key(n)].append(n)
    for p in plan['proposals']:
        original=old[p['note_ordinal']];matches=current[key(original)]
        if len(matches)!=1:continue
        node=matches[0]['node'];pitch=node.find('pitch');pitch.find('step').text=p['new_step'];pitch.find('octave').text=str(p['new_octave']);alter=pitch.find('alter')
        if alter is None:alter=ET.SubElement(pitch,'alter')
        alter.text=str(p['new_alter'])
        for c in node.findall('accidental'):node.remove(c)
        changes.append(p)
    ET.ElementTree(root).write(output,encoding='utf-8',xml_declaration=True);normalize(output,output)
    return {'changes':changes,'reference_used':False}

if __name__=='__main__':
    c=ROOT/'round20/first-inference/baseline/page-04';cache=ROOT/'round20/first-inference/page-04';out=ROOT/'round20/development-pitch-v1';out.mkdir(exist_ok=True)
    seg=json.loads((cache/'augmented-segmentation.json').read_text());beams=json.loads((cache/'beam-graph.json').read_text());graph=json.loads((cache/'source-events.json').read_text());p=plan(c/'source.png',c/'source.musicxml',c/'tokens.json',seg,beams,graph['octave_spans'],ROOT/'accidental-cnn/experiment3/model.pt');(out/'plan.json').write_text(json.dumps(p,indent=2));a=apply(p,cache/'source.candidate.musicxml',out/'candidate.musicxml');(out/'audit.json').write_text(json.dumps(a,indent=2));print(json.dumps([{'measure':v['measure'],'old':v['old_pitch'],'new':[v['new_step'],v['new_alter'],v['new_octave']]}for v in a['changes']],indent=2))
