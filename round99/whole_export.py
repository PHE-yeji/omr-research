"""Reconcile physical whole-chord source changes with existing note identities."""
import copy
import importlib.util
import sys
import types
from xml.etree import ElementTree as E
from pathlib import Path
from native_music import ROOT,write_case,previous
from source_whole_flags import plan

spec=importlib.util.spec_from_file_location('source_clock_export96_for99',ROOT/'round96/chord_export.py')
clock=importlib.util.module_from_spec(spec)
spec.loader.exec_module(clock)
sys.path[:0]=[str(ROOT/'round84'),str(ROOT/'round73')]
from source_staff_context import repair as context_repair
from copisteria_replay import reading
from copisteria import write

def musical_content(root):
    root=copy.deepcopy(root)
    for note in root.findall('.//note'):
        for child in list(note):
            if child.tag in ['pitch','accidental','lyric']:
                note.remove(child)
    return clock.canonical(root)

def canonical_native(case,native):
    owners=[{**{k:o[k]for k in ['part','measure','staff','voice']},
             'proof':None if o['source_proof']is None else dict(
                 symbol_index=o['source_proof']['symbol_index'],source_staff_index=o['source_proof']['source_staff'])}
            for o in native['native_notes']]
    tree=E.fromstring(native['candidate_xml'])
    tree,_=clock.tremolo_repair(tree,owners,clock.tremolo_plan(case))
    tree,_=context_repair(tree,reading(case))
    return tree

def retained_baseline(case,old_native,new_native):
    old_tree=canonical_native(case,old_native)
    result=canonical_native(case,new_native)
    old_rows,new_rows=clock.rows(old_native),clock.rows(new_native)
    original={o['identity']:n for o,n in zip(old_rows,old_tree.findall('.//note'))}
    iterator=iter(new_rows)
    for part in result.findall('part'):
        for measure in part.findall('measure'):
            for node in list(measure):
                if node.tag!='note':continue
                owner=next(iterator)
                if owner['identity']not in original:continue
                replacement=clock._aux(original[owner['identity']],node)
                at=list(measure).index(node)
                measure.remove(node);measure.insert(at,replacement)
    return result

def prepare(case,candidate,segmentation,gray=None):
    physical=plan(case,segmentation,gray)
    proposals=physical['proposals']
    old_source=previous.write_case(case,segmentation)
    new_native=write_case(case,segmentation,gray)
    current=E.parse(candidate).getroot()
    expected=retained_baseline(case,old_source,new_native)
    if musical_content(current)==musical_content(expected):
        old_ids={o['identity']for o in clock.rows(old_source)}
        for actual,node,owner in zip(current.findall('.//note'),expected.findall('.//note'),clock.rows(new_native)):
            if owner['identity']not in old_ids:
                assert clock.canonical(actual.find('pitch'))==clock.canonical(node.find('pitch')), 'Restored source member pitch changed'
                assert [clock.canonical(a)for a in actual.findall('accidental')]==[clock.canonical(a)for a in node.findall('accidental')], 'Restored source accidental changed'
        return current,dict(changes=[],new_notes=[],combined_native_owners=clock.rows(new_native),
            source_proved_repeated_application=True,source_whole_chord_proposals=proposals,
            inputs=[*physical['inputs'],dict(path=str(Path(candidate).resolve()),sha256=previous.sha(candidate))],
            all_original_pitches_lyrics_and_source_order_preserved=True,
            manual_transcription_used=False,whole_score_accuracy_verified=False)
    def old_native(case):
        return old_source

    def checked_previous(case,candidate):
        before=E.parse(candidate).getroot()
        assert musical_content(before)==musical_content(canonical_native(case,old_native(case))), 'Current original source clock/context differs'
        return before,{}

    def validate_new(case,segmentation,new_rows,old_notes,old_owners,gray):
        result=[]
        for row in new_rows:
            symbol=row['source_proof']['symbol_index']
            choices=[p for p in proposals if p['member_symbol']==symbol
                     and p['source_staff']==row['source_proof']['source_staff']]
            if len(choices)!=1:
                raise clock.MissingNewNoteEvidence('Restored whole note lacks exact source whole-group evidence')
            proof=choices[0]
            roots=[(n,o)for n,o in zip(old_notes,old_owners)if o['source_proof']
                   and o['source_proof']['symbol_index']==proof['root_symbol']
                   and o['source_proof']['source_staff']==proof['source_staff']]
            assert len(roots)==1
            root,owner=roots[0]
            assert all(row[k]==owner[k]for k in ['part','measure','staff','voice'])
            node=E.fromstring(row['xml'])
            assert node.find('chord')is not None and node.findtext('type')=='whole'
            assert node.findtext('duration')==root.findtext('duration') and root.findtext('type')=='whole'
            assert node.find('time-modification')is None and node.find('grace')is None
            step,octave=write._pitch(proof['source_context']['clef'],proof['source_positions'][1]['v'])
            alteration=write.key_alter(step,proof['source_context']['key'])
            assert (node.findtext('pitch/step'),int(node.findtext('pitch/octave')),int(node.findtext('pitch/alter','0')))==(step,octave,alteration)
            result.append(dict(identity=list(row['identity']),source_whole_group=proof,
                alteration_basis='actual_source_clef_key_glyphs_and_no_detected_prior_accidental',reference_used=False))
        return result

    private=types.FunctionType(clock.prepare.__code__,{**clock.prepare.__globals__,
        'whole_only':old_native,'write_case':lambda *args,**kwargs:new_native,'checked_previous':checked_previous,
        'validate_new':validate_new},clock.prepare.__name__,clock.prepare.__defaults__)
    root,audit=private(case,candidate,segmentation,gray)
    audit['source_whole_chord_proposals']=proposals
    return root,audit
