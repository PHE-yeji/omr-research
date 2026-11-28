"""Replace gross contradictory staff positions only from independent source ink.

This changes the reader's diatonic position hypothesis, not its timing. Original
model values and source proofs are retained. Remaining pitch/alteration/role
correctness is not certified by this layer.
"""
import copy
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import cv2
import numpy as np

from copisteria_replay import reading
from copisteria import write

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts'),
              str(ROOT/'round9'),str(ROOT.parent/'optimal-omr/scripts')]
from source_small_clef_context import read as read_clef
from source_consensus_ruler_pitch import read as read_pitch
from octave_lines import staff_lines
from xml_events import analyze
from run_checks import schema
from lxml import etree

load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def propose(case,segmentation,gray=None):
    case,segmentation=Path(case),Path(segmentation)
    if gray is None:
        gray=cv2.imread(str(case/'source.png'),0)
    seg=load(segmentation)
    rd=reading(case)
    provenance=load(ROOT/f'round73/source-provenance-v1/{case.parent.name}/{case.name}/provenance.json')
    emitted={n['proof']['symbol_index']for n in provenance['notes']if n['pitched']}
    # Source-clef proof cannot be used under a contradictory exported clef.
    exported_clefs={}
    for pi,part in enumerate(ET.parse(case/'source.musicxml').getroot().findall('part'),1):
        active={}
        for mi,measure in enumerate(part.findall('measure'),1):
            for node in measure:
                if node.tag=='attributes':
                    for c in node.findall('clef'):
                        active[c.get('number','1')]=(c.findtext('sign'),int(c.findtext('line','0')),int(c.findtext('clef-octave-change','0')))
                elif node.tag=='note':
                    for owned in provenance['notes']:
                        if owned['part']==pi and owned['measure']==mi and owned['pitched'] and owned['staff']==node.findtext('staff','1'):
                            exported_clefs.setdefault(owned['proof']['symbol_index'],set()).add(active.get(owned['staff']))
    result={'changes':[],'review':[],'inputs':[{'path':str(p.resolve()),'sha256':sha(p)}for p in
        [case/'source.png',case/'source.musicxml',case/'layout.json',case/'source.reading.json',segmentation]],
        'source_pixels_modified':False,'reference_used':False,'full_pitch_accuracy_verified':False}
    clefs={}
    for sid in sorted(emitted):
        symbol=rd.layout.syms[sid]
        staff=rd.layout.staves[symbol.staff]
        original=rd.tok[sid]['pos']['v']
        approximate=((staff.y0+staff.y1)/2-symbol.cy)/(staff.sp/2)
        if abs(original-approximate)<12:
            continue
        record={'symbol_index':sid,'source_staff':symbol.staff,'original_position':original,
                'approximate_source_position':approximate}
        result['review'].append(record)
        # A physical glyph inside this actual staff must have a unique matching
        # staff in the independently segmented homr geometry.
        candidates=[]
        for si,st in enumerate(seg['staffs']):
            ys=staff_lines(st,symbol.cx)
            distance=max(abs(ys[0]-staff.y0),abs(ys[-1]-staff.y1))/staff.sp
            if distance<.5:
                candidates.append(si)
        if len(candidates)!=1:
            record['reason']='physical_five_line_staff_not_unique';continue
        si=candidates[0];physical=seg['staffs'][si]
        if symbol.staff not in clefs:
            hypotheses=[s for s in rd.layout.syms if s.staff==symbol.staff
                and write._real(rd,s.i)and write._cls(rd,s.i).startswith('clef_')
                and s.cx<staff.x0+7*staff.sp]
            answers=[read_clef(gray,physical,[s.cx,s.cy])for s in hypotheses]
            accepted=[a for a in answers if a.get('accepted')]
            clefs[symbol.staff]=accepted[0]if len(accepted)==1 else None
        clef=clefs[symbol.staff]
        if clef is None:
            record['reason']='independent_local_clef_not_confirmed';continue
        source_clef=(clef['sign'],clef['line'],clef['octave_change'])
        if exported_clefs.get(sid)!={source_clef}:
            record['reason']='source_clef_contradicts_or_does_not_uniquely_match_export';continue
        # Any further clef or octave span between the local header and this
        # note makes this narrow proof insufficient; retain the model there.
        other_context=[s for s in rd.layout.syms if s.staff==symbol.staff
            and write._real(rd,s.i)and s.cx<symbol.cx and s.cx>clef['box'][0]+clef['box'][2]+staff.sp
            and write._cls(rd,s.i).startswith(('clef_','octave_'))]
        if other_context:
            record['reason']='intervening_clef_or_octave_context';continue
        unit=clef['unit']
        heads=[]
        for hi,head in enumerate(seg['heads']):
            x,y=head['center'];distance=float(np.linalg.norm((np.array([x,y])-[symbol.cx,symbol.cy])/unit))
            if distance<.4 and symbol.box[0]-.2*unit<x<symbol.box[2]+.2*unit and symbol.box[1]-.2*unit<y<symbol.box[3]+.2*unit:
                heads.append((hi,head,distance))
        if len(heads)!=1:
            record['reason']='independent_source_head_not_unique';continue
        hi,head,distance=heads[0]
        x,y=head['center'];xa,xb=max(0,round(x-.45*unit)),min(gray.shape[1],round(x+.45*unit)+1)
        ya,yb=max(0,round(y-.25*unit)),min(gray.shape[0],round(y+.25*unit)+1)
        actual_ink=float(np.mean(gray[ya:yb,xa:xb]<140))
        if actual_ink<.65:
            record['reason']='source_head_ink_missing';continue
        pitch=read_pitch(gray,head,physical,(clef['sign'],clef['line'],clef['octave_change']),unit)
        if pitch is None:
            record['reason']='five_measured_line_pitch_ambiguous';continue
        # The source clef must agree with the owning writer's currently active
        # header; an independent contradiction here needs a separate clef fix.
        cls=f'{clef["sign"]}{clef["line"]}'
        if clef['octave_change']:
            record['reason']='octave_clef_requires_separate_context';continue
        center_index=write.MID_LINE.get(cls)
        if center_index is None:
            record['reason']='unsupported_source_clef';continue
        position=pitch['index']-center_index
        if abs(position-approximate)>.7:
            record['reason']='source_lattice_and_reader_staff_disagree';continue
        record.update(reason='source_proved_gross_position_contradiction',physical_staff_index=si,
            independent_head_id=hi,head=head,head_distance_spaces=distance,actual_head_ink_fraction=actual_ink,
            local_source_clef=clef,source_pitch_proof=pitch,new_position=position,
            new_diatonic_index=pitch['index'],original_model_record=copy.deepcopy(rd.tok[sid]['pos']))
        result['changes'].append(copy.deepcopy(record))
    return result


def correct(case,segmentation,output):
    case,output=Path(case),Path(output)
    output.mkdir(parents=True,exist_ok=False)
    plan=propose(case,segmentation)
    rd=reading(case)
    for change in plan['changes']:
        # p is not repurposed as confidence in a source-derived alternative.
        rd.tok[change['symbol_index']]['pos']={'v':change['new_position'],
            'source_evidence':'independent_clef_head_and_five_long_lines'}
    candidate=output/'candidate.musicxml'
    candidate.write_text(write.write(rd),encoding='utf-8')
    before,old=analyze(case/'source.musicxml');after,new=analyze(candidate)
    invariant=lambda e:{k:v for k,v in e.items()if k not in ['step','alter','octave','accidental']}
    assert len(old)==len(new)and list(map(invariant,old))==list(map(invariant,new)), 'Position fix altered timing/count/role'
    changed=[]
    provenance=load(ROOT/f'round73/source-provenance-v1/{case.parent.name}/{case.name}/provenance.json')['notes']
    permitted={c['symbol_index']for c in plan['changes']}
    for i,(a,b)in enumerate(zip(old,new)):
        difference={k:[a[k],b[k]]for k in a if a[k]!=b[k]}
        if difference:
            assert provenance[i]['proof']['symbol_index'] in permitted, 'Unproved downstream pitch change'
            changed.append({'event_index_with_rests':i,'changes':difference})
    validator=schema();tree=etree.parse(str(candidate))
    audit={'case':str(case.resolve()),'candidate':str(candidate.resolve()),'candidate_sha256':sha(candidate),
        'plan':plan,'actual_event_changes':changed,'source_position_overrides':len(plan['changes']),
        'all_music_events_preserved_except_source_proved_pitch_fields':True,
        'schema_valid':validator.validate(tree),'schema_errors':[str(e)for e in validator.error_log],
        'source_musical_correctness_verified':False,'whole_score_perfect_support_verified':False}
    assert all(sha(r['path'])==r['sha256']for r in plan['inputs'])
    (output/'audit.json').write_text(json.dumps(audit,indent=2))
    return audit
