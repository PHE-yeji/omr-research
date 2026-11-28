"""Source-gated whole-second attachment inside the original native writer."""
import sys
import inspect
import hashlib
import re
import xml.etree.ElementTree as E
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'round73'))
from copisteria_replay import reading
from copisteria import write
from source_whole_seconds import plan


def write_case(case,gray=None):
    case=Path(case)
    rd=reading(case)
    baseline=write.write(rd)
    assert E.tostring(E.fromstring(baseline))==E.tostring(E.parse(case/'source.musicxml').getroot()),'Native baseline is not the preserved owning-writer output'
    proposals=plan(case,gray);allowed={(p['member_symbol'],p['root_symbol']):p for p in proposals};log={}
    owning=write._voices
    source=inspect.getsource(owning)
    original='abs(r.x - e.x) <= 1.5 * sp'
    assert source.count(original)==1,'Owning writer attachment condition changed; re-audit before patching'
    def can_attach(member,root,sp):
        if abs(root.x-member.x)<=1.5*sp:return True
        pair=(member.si,root.si)
        if pair not in allowed or member.typ!='whole'or root.typ!='whole'or member.voice!=root.voice:return False
        if not 1.5*sp<abs(root.x-member.x)<2.25*sp:return False
        log[pair]=dict(member_symbol=member.si,root_symbol=root.si,actual_distance_spaces=abs(root.x-member.x)/sp,
                       source_proof=allowed[pair],native_coordinates_unchanged=True)
        return True
    # Only the nearest-root predicate is extended. All native voice, rhythm,
    # tuplet and clipping logic is byte-identical owning code. The module and
    # original first predictions stay frozen; the patch exists for this call.
    namespace=dict(write.__dict__);namespace['_source_whole_can_attach']=can_attach
    patched=source.replace(original,'_source_whole_can_attach(e, r, sp)')
    exec(compile(patched,'<source-gated-native-whole-seconds>','exec'),namespace)
    owning_note=write._note;captured=[]
    def tagged_note(measure,event,*args,**kwargs):
        returned=owning_note(measure,event,*args,**kwargs)
        node=measure.findall('note')[-1]
        node.set('source-native-proof',str(len(captured)))
        symbol=rd.layout.syms[event.si]if 0<=event.si<len(rd.layout.syms)else None
        captured.append(dict(symbol_index=event.si,kind=event.kind,
                             source_staff=symbol.staff if symbol is not None else None,
                             source_box=list(symbol.box)if symbol is not None else None))
        return returned
    try:
        write._voices=namespace['_voices']
        write._note=tagged_note
        candidate=write.write(rd)
    finally:
        write._voices=owning
        write._note=owning_note
    tree=E.fromstring(candidate);native_notes=[];ordinal=0
    for pi,part in enumerate(tree.findall('part'),1):
        for mi,measure in enumerate(part.findall('measure'),1):
            for node in measure.findall('note'):
                tag=node.attrib.pop('source-native-proof',None)
                proof=captured[int(tag)]if tag is not None else None
                native_notes.append(dict(ordinal=ordinal,part=pi,measure=mi,staff=node.findtext('staff','1'),
                                         voice=node.findtext('voice','1'),source_proof=proof,
                                         xml=E.tostring(node,encoding='unicode')))
                ordinal+=1
    candidate=re.sub(r' source-native-proof="\d+"','',candidate)
    assert E.tostring(tree)==E.tostring(E.fromstring(candidate))
    return dict(baseline_xml=baseline,candidate_xml=candidate,proposals=proposals,extended_attachments=list(log.values()),
                native_notes=native_notes,
                owning_voices_function_sha256=hashlib.sha256(source.encode()).hexdigest(),
                native_source_coordinates_unchanged=True,original_tree_exact=True,
                source_predicate='source-proved stemless whole-note second only',reference_used=False)
