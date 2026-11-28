"""Reserialize only proved clock movements, retaining source note/mark nodes.

Unprinted, unowned tail rests are scheduler padding; their tail is adjusted or
removed when a proved real note now occupies it. No printed rest is changed.
"""
import copy
import json
import sys
import xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path
from source_crossstaff_clock import plan as replan,sha

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'round9'),str(ROOT.parent/'optimal-omr/scripts')]
from run_checks import schema
from lxml import etree
from xml_events import analyze

def canonical(node):
    node=copy.deepcopy(node)
    for n in node.iter():
        n.tail=None
        if n.text is not None and not n.text.strip():n.text=None
    return ET.tostring(node)

def rewrite(measure,division,identity,onsets,rest_changes):
    children=[];original_clock=F(0);clock=F(0);old_last=F(0)
    def move(to):
        nonlocal clock
        gap=to-clock
        if not gap:return
        units=abs(gap)*division;assert units.denominator==1
        child=ET.Element('forward'if gap>0 else'backup')
        ET.SubElement(child,'duration').text=str(int(units));children.append(child);clock=to
    for node in list(measure):
        if node.tag in ['backup','forward']:
            original_clock+=F(int(node.findtext('duration')),division)*(-1 if node.tag=='backup'else 1)
            continue
        if node.tag=='note':
            ordinal=identity[id(node)]
            chord=node.find('chord')is not None;grace=node.find('grace')is not None
            onset=old_last if chord else original_clock
            if not chord:old_last=onset
            duration=F(int(node.findtext('duration','0')),division)
            if not chord and not grace:original_clock+=duration
            update=rest_changes.get(ordinal)
            if update and update['remove']:continue
            desired=F(update['onset'])if update else onsets.get(ordinal,onset)
            if not chord:move(desired)
            if update:
                value=F(update['duration'])*division;assert value.denominator==1
                node.find('duration').text=str(int(value));duration=F(update['duration'])
            children.append(node)
            if not chord and not grace:clock+=duration
        else:
            # Directions, changes of clef/key and all other original nodes keep
            # both their content and original encoded absolute clock position.
            move(original_clock);children.append(node)
            if node.tag=='attributes'and node.findtext('divisions'):
                division=int(node.findtext('divisions'))
    measure[:]=children

def apply(p,candidate,target):
    candidate,target=Path(candidate),Path(target)
    assert not target.exists()and target.resolve()!=candidate.resolve()
    assert not p['source_override_for_counterexample']
    assert all(sha(r['path'])==r['sha256']for r in p['inputs'])
    assert replan(p['case'],candidate,p['inputs'][-1]['path'])==p,'Stale or modified source plan'
    root=ET.parse(candidate).getroot();original=copy.deepcopy(root)
    before=analyze(candidate)[1];notes=list(root.iter('note'));identity={id(n):i for i,n in enumerate(notes)}
    ownpath=ROOT/f'round73/source-provenance-v1/{Path(p["case"]).parent.name}/{Path(p["case"]).name}/provenance.json'
    provenance=json.loads(ownpath.read_text())['notes']
    changed=[];withheld=[];onsets={};rest_updates={};accepted={}
    for proposal in p['proposals']:
        pi,mi=proposal['part'],proposal['measure'];length=F(proposal['source_stream_length'])
        rows=proposal['rows'];rest_changes={};valid=True
        for i,e in enumerate(before):
            if e['part']!=pi or e['measure_index']!=mi or not e['rest']:continue
            assert notes[i].get('print-object')=='no'and provenance[i]['proof']is None
            voices=[r for r in rows if(r['voice'],r['staff'])==(e['voice'],e['staff'])]
            old_end=max((F(r['original_onset'])+F(r['duration'])for r in voices),default=F(0))
            if F(e['onset'])!=old_end or F(e['onset'])+F(e['duration'])!=length:
                valid=False;break
            new_end=max((F(r['onset'])+F(r['duration'])for r in voices),default=F(0))
            if new_end>length:valid=False;break
            rest_changes[i]={'onset':str(new_end),'duration':str(length-new_end),
                'remove':new_end==length,'original_onset':e['onset'],'original_duration':e['duration'],
                'basis':'unprinted_unowned_scheduler_tail_after_proved_source_notes'}
        # Preserve existing voices and avoid introducing overlaps there.
        groups={}
        for r in rows:groups.setdefault((r['staff'],r['voice']),[]).append(r)
        for rr in groups.values():
            rr.sort(key=lambda r:F(r['onset']))
            if any(F(a['onset'])+F(a['duration'])>F(b['onset'])for a,b in zip(rr,rr[1:])):valid=False
        if not valid:
            withheld.append({'part':pi,'measure':mi,'reason':'synthetic_tail_or_existing_voice_requires_separate_proof'});continue
        accepted[pi,mi]=proposal
        onsets.update({r['note_ordinal_with_rests']:F(r['onset'])for r in rows})
        rest_updates.update(rest_changes)
        changed.extend({'note_ordinal_with_rests':r['note_ordinal_with_rests'],
            'old_onset':r['original_onset'],'new_onset':r['onset']}for r in rows if r['onset']!=r['original_onset'])
    for pi,part in enumerate(root.findall('part'),1):
        division=1
        for mi,measure in enumerate(part.findall('measure'),1):
            start_division=division
            for attr in measure.findall('attributes'):
                if attr.findtext('divisions'):division=int(attr.findtext('divisions'))
            if(pi,mi)in accepted:
                rewrite(measure,start_division,identity,onsets,rest_updates)
    target.parent.mkdir(parents=True,exist_ok=True)
    ET.ElementTree(root).write(target,encoding='utf-8',xml_declaration=True)
    schema().assertValid(etree.parse(str(target)))
    after=analyze(target)[1];retained=list(root.iter('note'))
    assert len(after)==len(retained)
    removed={i for i,r in rest_updates.items()if r['remove']}
    assert [identity[id(n)]for n in retained]==[i for i in range(len(notes))if i not in removed]
    original_nodes=list(original.iter('note'))
    for n,new in zip(retained,after):
        ordinal=identity[id(n)];expected={**before[ordinal]}
        if ordinal in onsets:expected['onset']=str(onsets[ordinal])
        if ordinal in rest_updates:
            r=rest_updates[ordinal];expected.update(onset=r['onset'],duration=r['duration'])
        assert new==expected,('Unexpected music event change',ordinal,new,expected)
        if ordinal not in rest_updates:
            assert canonical(n)==canonical(original_nodes[ordinal]),'Source note content changed'
    for pi,(a,b)in enumerate(zip(original.findall('part'),root.findall('part')),1):
        for mi,(am,bm)in enumerate(zip(a.findall('measure'),b.findall('measure')),1):
            if(pi,mi)not in accepted:assert canonical(am)==canonical(bm)
            # All expressive/contextual nodes remain, even in changed bars.
            if(pi,mi)in accepted:
                keep=lambda m:[canonical(n)for n in m if n.tag not in ['note','backup','forward']]
                assert keep(am)==keep(bm)
    return {'candidate':str(target.resolve()),'candidate_sha256':sha(target),
        'accepted_bars':[{'part':pi,'measure':mi}for pi,mi in accepted],
        'changed_source_onsets':changed,'synthetic_tail_changes':rest_updates,'withheld':withheld,
        'all_source_note_content_preserved':True,'all_original_nonclock_context_nodes_preserved':True,
        'schema_valid':True,'only_proposed_clocks_changed':True,
        'whole_score_perfect_support_verified':False,'reference_used':False}
