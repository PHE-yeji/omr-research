"""Apply only source-supported native chord/clock deltas to refined candidates.

Current pitches, lyrics and expressions are retained by original source identity.
Only the owning writer's timing skeleton and changed chord/stem/beam fields move.
"""
import copy
import json
import sys
import xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path
import numpy as np
from source_native_chord_flags import ROOT,load,sha
from source_group_geometry import plan as group_geometry
sys.path[:0]=[str(ROOT/'round79'),str(ROOT/'round9'),str(ROOT.parent/'optimal-omr/scripts')]
from verify_checkpoint import canonical
from xml_events import analyze
from run_checks import schema
from lxml import etree

def original_ordinals(folder):
    own=load(ROOT/'round73/source-provenance-v1'/folder/'provenance.json')['notes']
    removed={int(i)for i,r in load(ROOT/'round74/combined-candidates-v2'/folder/'audit.json')['synthetic_tail_changes'].items()if r['remove']}
    vector=[i for i in range(len(own))if i not in removed]
    for stage in ['round78/music-recovery-v1','round79/music-recovery-v1','round80/music-recovery-v1','round81/music-recovery-v1']:
        vector=[None if r['old_ordinal']is None else vector[r['old_ordinal']]for r in load(ROOT/stage/folder/'audit.json')['lineage']]
    return vector

def without_notes(m):
    m=copy.deepcopy(m)
    for n in m.findall('note'):m.remove(n)
    return canonical(m)

def aux(n,tag):return [canonical(c)for c in n.findall(tag)]
def sync_aux(current,old,new):
    changes=[]
    for tag in ['chord','stem','beam']:
        if aux(old,tag)==aux(new,tag):continue
        assert aux(current,tag)==aux(old,tag),'Prior refined auxiliary field conflicts with native delta'
        for c in current.findall(tag):current.remove(c)
        if tag=='chord':at=0
        else:
            after={'notehead','notehead-text','staff','beam','notations','lyric','play','listen'}if tag=='stem'else{'notations','lyric','play','listen'}
            at=next((i for i,c in enumerate(current)if c.tag in after),len(current))
        for c in new.findall(tag):current.insert(at,copy.deepcopy(c));at+=1
        changes.append(tag)
    return changes

def validate_additions(case,newrows,current_events):
    if not newrows:return {'proposals':[],'new_note_proofs':[],'inputs':[],'reference_used':False}
    required={r['proof']['symbol_index']for r in newrows};geo=group_geometry(case,required_symbols=required)
    assert not geo['counterexample_source_override']
    source_tokens=[t for voice in load(ROOT/'round72/homr-first-v1'/case.parent.name/case.name/'tokens.json')for t in voice]
    proofs=[];layout=load(case/'layout.json')
    for r in newrows:
        e=r['actual_event'];assert r['pitched']and r['proof']and e['actual_notes']is None and e['normal_notes']is None
        si=r['proof']['symbol_index'];options=[(g,b)for g in geo['proposals']for b in g['bodies']if b['symbol']==si];assert len(options)==1,'New native note requires unique actual source body proof'
        g,b=options[0]
        assert(e['step'],int(e['octave']),e['type'],e['dots'])==(b['step'],b['octave'],g['type'],g['dots'])
        nominal={'quarter':F(1),'eighth':F(1,2),'16th':F(1,4)}[g['type']]*(F(2)-F(1,2**g['dots']))
        assert F(e['duration'])==nominal
        previous=[old for old in current_events if old['part']==e['part']and old['measure_index']==e['measure_index']and old['voice']==e['voice']and old['staff']==e['staff']and old['step']==e['step']and old['octave']==e['octave']]
        assert previous and {old['alter']for old in previous}=={e['alter']},'New alteration requires existing same-pitch source context'
        assert not any(s.get('staff')==g['source_staff']and s.get('bar')==g['bar']and s['cls'].startswith('accid_')for s in layout['syms'])
        corroboration=[]
        for candidate in g['bodies']:
            step,octave=candidate['step'],candidate['octave'];newmatch=[n['actual_event']for n in newrows if n['proof']['symbol_index']==candidate['symbol']]
            if not newmatch:continue
            alteration=int(newmatch[0]['alter']);lift={-2:'bb',-1:'b',0:'_',1:'#',2:'##'}.get(alteration)
            corroboration += [t for t in source_tokens if t.get('image_coordinates')and t.get('pitch')==f'{step}{octave}'and t.get('lift')==lift and t.get('rhythm')=={'quarter':'note_4','eighth':'note_8','16th':'note_16'}[g['type']]and np.linalg.norm(np.asarray(t['image_coordinates'])-candidate['head']['center'])<.75*g['unit']]
        assert corroboration,'Restored group needs independent source-token corroboration'
        proofs.append({'identity':r['identity'],'actual_event':e,'source_group':g,'source_body':b,'independent_source_tokens':corroboration,'alteration_basis':'same_written_pitch_in_existing_source_bar_and_no_detected_explicit_accidental','reference_used':False})
    geo['new_note_proofs']=proofs;return geo

def export(work,page,output):
    folder=f'{work}/page-{page:02}';case=ROOT/'round73/copisteria-first-v1'/folder;base=ROOT/'round81/final-candidates-v2'/folder/'candidate.musicxml'
    output=Path(output);assert not output.exists();root=ET.parse(base).getroot();original=copy.deepcopy(root);oldnodes=list(root.iter('note'));old_events=analyze(base)[1]
    identity_by_node={id(n):i for i,n in enumerate(oldnodes)};native_dir=ROOT/'round82/native-replays-v1'/folder;measure_changes=[];new_assignments=[];old_bindings={};allowed_targets={};new_geometry=None
    if native_dir.exists():
        native_audit=load(native_dir/'audit.json');assert native_audit['old_native_replay_exact']and native_audit['all_other_native_measures_exact']
        before=ET.parse(native_dir/'before.musicxml').getroot();after=ET.parse(native_dir/'after.musicxml').getroot()
        oldrows=load(native_dir/'before-provenance.json')['notes'];newrows=load(native_dir/'after-provenance.json')['notes'];oldnative_nodes=list(before.iter('note'));newnative_nodes=list(after.iter('note'))
        vector=original_ordinals(folder);assert len(vector)==len(oldnodes)
        for i,ordinal in enumerate(vector):
            if ordinal is not None:
                row=oldrows[ordinal];identity=tuple(row['identity']);assert identity not in old_bindings;old_bindings[identity]=(i,row,oldnodes[i])
        new_geometry=validate_additions(case,native_audit['new_native_source_events'],old_events)
        for change in native_audit['event_changes']:
            assert {k for k in change['old_event']if change['old_event'][k]!=change['new_event'][k]}<={'onset','chord'}
        for target in native_audit['changed_measures']:
            pi,mi=target['part'],target['measure'];part=root.findall('part')[pi-1];current=part.findall('measure')[mi-1];oldm=before.findall('part')[pi-1].findall('measure')[mi-1];newm=copy.deepcopy(after.findall('part')[pi-1].findall('measure')[mi-1])
            assert without_notes(current)==without_notes(oldm),'Prior source timing/controls already changed this bar'
            relevant=[r for r in newrows if r['part']==pi and r['measure']==mi];nodes=newm.findall('note');assert len(relevant)==len(nodes)
            row_old={tuple(r['identity']):r for r in oldrows if r['part']==pi and r['measure']==mi}
            assert len(current.findall('note'))==len(row_old),'Recovered prior note overlaps native delta'
            note_changes=[]
            for n,r in zip(nodes,relevant):
                key=tuple(r['identity']);event=r['actual_event'];at=list(newm).index(n)
                if key in old_bindings:
                    oldi,oldrow,oldnode=old_bindings[key];assert oldi not in allowed_targets
                    oldnative=oldrow['actual_event'];previous=old_events[oldi]
                    for field in ['part','measure_index','voice','staff','onset','duration','rest','grace','chord','type','dots','actual_notes','normal_notes']:assert previous[field]==oldnative[field],('Prior refined clock conflicts with native delta',field)
                    replacement=copy.deepcopy(oldnode);tags=sync_aux(replacement,oldnative_nodes[oldrow['ordinal']],newnative_nodes[r['ordinal']])
                    identity_by_node[id(replacement)]=oldi;allowed_targets[oldi]=event
                    note_changes.append({'old_ordinal':oldi,'source_identity':r['identity'],'changed_aux_tags':tags,'old_event':previous,'new_native_event':event})
                else:
                    assert any(p['identity']==r['identity']for p in new_geometry['new_note_proofs'])
                    replacement=copy.deepcopy(n);identity_by_node[id(replacement)]=None
                    new_assignments.append({'node':replacement,'source_identity':r['identity'],'source_proof':r})
                newm.remove(n);newm.insert(at,replacement)
            oldxml=ET.tostring(current,encoding='unicode');at=list(part).index(current);part.remove(current);part.insert(at,newm)
            measure_changes.append({'part':pi,'measure':mi,'old_measure_xml':oldxml,'source_native_delta':target,'notes':note_changes})
    output.mkdir(parents=True);file=output/'candidate.musicxml';ET.ElementTree(root).write(file,encoding='utf-8',xml_declaration=True)
    schema().assertValid(etree.parse(str(file)));events=analyze(file)[1];nodes=list(root.iter('note'));clock_changes=[]
    seen=[]
    for i,(n,e)in enumerate(zip(nodes,events)):
        oldi=identity_by_node[id(n)]
        if oldi is None:continue
        seen.append(oldi);previous=old_events[oldi]
        delta={k for k in previous if previous[k]!=e[k]};assert delta<={'onset','chord'}
        if oldi in allowed_targets:
            expected=allowed_targets[oldi]
            for k in ['part','measure_index','voice','staff','onset','duration','rest','grace','chord','type','dots','actual_notes','normal_notes']:assert e[k]==expected[k]
        else:assert not delta
        a,b=copy.deepcopy(oldnodes[oldi]),copy.deepcopy(n)
        for note in [a,b]:
            for c in list(note):
                if c.tag in ['chord','stem','beam']:note.remove(c)
        assert canonical(a)==canonical(b),'Old pitch/text/expression node changed'
        if delta:clock_changes.append({'old_ordinal':oldi,'new_ordinal':i,'old_event':previous,'new_event':e,'fields':sorted(delta)})
    assert sorted(seen)==list(range(len(oldnodes)))
    restore=copy.deepcopy(root)
    for c in measure_changes:
        part=restore.findall('part')[c['part']-1];m=part.findall('measure')[c['measure']-1];at=list(part).index(m);old=ET.fromstring(c['old_measure_xml']);old.tail=m.tail;part.remove(m);part.insert(at,old)
    assert canonical(restore)==canonical(original)
    result={'candidate':str(file.resolve()),'candidate_sha256':sha(file),'base_candidate':str(base),'base_candidate_sha256':sha(base),
        'native_audit':str(native_dir/'audit.json')if native_dir.exists()else None,'new_geometry':new_geometry,'measure_changes':measure_changes,'existing_event_changes':clock_changes,
        'new_notes':[{'new_ordinal':nodes.index(p['node']),'source_identity':p['source_identity'],'source_proof':p['source_proof']}for p in new_assignments],
        'lineage':[{'new_ordinal':i,'old_ordinal':identity_by_node[id(n)]}for i,n in enumerate(nodes)],
        'all_previous_pitch_duration_voice_staff_text_and_expressions_preserved':True,'all_native_timing_changes_owned_by_source':True,'reverse_measure_restoration_exact':True,'schema_valid':True,'reference_used':False,'whole_score_perfect_support_verified':False}
    (output/'audit.json').write_text(json.dumps(result,indent=2));return result
