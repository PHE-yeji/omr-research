"""Recover independent source-system fragments from a concatenated homr part.

This is a review product, not a complete synchronized score. All existing music
events and measure children are retained. Source role identity, bar alignment,
inherited layout/meter correctness and cross-fragment ties need further work.
"""
import copy
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT.parent/'homr'), str(ROOT/'scripts'), str(ROOT/'round9'),
                str(ROOT.parent/'optimal-omr/scripts')]
from homr import music_xml_generator as generator
from homr.transformer.vocabulary import EncodedSymbol
from run_checks import schema
from lxml import etree
from xml_events import analyze

load = lambda p: json.loads(Path(p).read_text(encoding='utf-8'))
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def choose_geometry_owner(symbols, candidates):
    ys = [s['image_coordinates'][1] for s in symbols
          if s.get('image_coordinates') is not None
          and s['rhythm'].startswith(('note', 'rest'))]
    if not ys:
        return None
    costs = [float(np.median([min(abs(y-np.mean(staff['ys']))/staff['unit']
                                for staff in group) for y in ys]))for group in candidates]
    order = np.argsort(costs)
    best = int(order[0])
    margin = costs[order[1]]-costs[best] if len(order)>1 else float('inf')
    if costs[best]>4 or margin<3:
        return None
    return {'index': best, 'median_distance_spaces': costs[best], 'margin': margin}


def replay_all_notes(root, voices):
    built = []
    for pi, voice in enumerate(voices):
        symbols = []
        for ti, t in enumerate(voice):
            symbol = EncodedSymbol(**{k: t[k]for k in ['rhythm','pitch','lift','articulation','slur','position']})
            symbol._fragment_source = f'{pi}:{ti}'
            symbols.append(symbol)
        built.append(symbols)
    saved = {name: getattr(generator,name)for name in ['build_note_or_rest','build_measure_rest']}
    def wrap(function):
        def tagged(symbol, *args, **kwargs):
            node = function(symbol,*args,**kwargs)
            token = getattr(symbol,'_fragment_source',None)
            if token is not None:
                node.set('source-fragment-token',token)
            return node
        return tagged
    try:
        for name, function in saved.items():
            setattr(generator,name,wrap(function))
        replay = generator.generate_xml(generator.XmlGeneratorArguments(),built,'')
    finally:
        for name, function in saved.items():
            setattr(generator,name,function)
    actual, generated = list(root.iter('note')), list(replay.iter('note'))
    assert len(actual)==len(generated), 'Nonexact generator replay'
    mapping = {}
    for a,b in zip(actual,generated):
        token = b.attrib.pop('source-fragment-token',None)
        assert ET.tostring(a)==ET.tostring(b), 'Nonexact note/rest generator replay'
        assert token is not None, 'Synthetic note/rest ownership unresolved'
        mapping[id(a)] = tuple(map(int,token.split(':')))
    return mapping


def export_fragments(case, candidate, output):
    case,candidate,output = Path(case),Path(candidate),Path(output)
    output.mkdir(parents=True,exist_ok=False)
    voices, systems = load(case/'tokens.json'),load(case/'systems.json')
    assert len(voices)==1, 'This recovery targets the owning one-part layout fallback'
    raw = ET.parse(case/'source.musicxml').getroot()
    current = ET.parse(candidate).getroot()
    assert len(raw.findall('part'))==len(current.findall('part'))==1
    token_owner = replay_all_notes(raw,voices)
    groups, physical = [], []
    for system in systems:
        for slot, part in enumerate(system['parts']):
            p = np.array([q['source_lines']for q in part['points']])
            y = np.median(p[:,:,1],axis=0)
            groups.append([{'ys':y[i:i+5].tolist(), 'unit':float(np.median(np.diff(y[i:i+5])))}
                           for i in range(0,len(y),5)])
            physical.append({'system':system['index'],'part_slot':slot,
                             'grandstaff':part['is_grandstaff']})
    chunks, table = [], {}
    chunk = []
    for ti, symbol in enumerate(voices[0]):
        if symbol['rhythm']=='newline':
            if chunk:
                chunks.append(chunk)
                chunk = []
        else:
            table[ti] = len(chunks)
            chunk.append(symbol)
    if chunk:
        chunks.append(chunk)
    assert len(chunks)==len(groups), 'Chunk/system count mismatch'
    owners = [choose_geometry_owner(chunk,groups)for chunk in chunks]
    assert all(o is not None for o in owners), 'Ambiguous source chunk geometry'
    assert len({o['index']for o in owners})==len(groups), 'Nonbijective source ownership'
    raw_measures = raw.findall('part/measure')
    measures = current.findall('part/measure')
    assert len(raw_measures)==len(measures)
    bychunk = [[]for _ in chunks]
    before_states, state = [], {}
    retained = []
    for mi,(rm,cm) in enumerate(zip(raw_measures,measures)):
        before_states.append(copy.deepcopy(state))
        ns = rm.findall('note')
        assert len(ns)==len(cm.findall('note'))
        ids = {table[token_owner[id(n)][1]] for n in ns}
        assert len(ids)==1, f'Mixed or missing source ownership in measure {mi+1}'
        ci = ids.pop()
        bychunk[ci].append(mi)
        retained.append((mi,ET.tostring(cm)))
        for a in cm.findall('attributes'):
            for child in a:
                if child.tag in ['divisions','key','time','staves','part-symbol','clef','transpose','staff-details']:
                    state[(child.tag,child.get('number'))] = copy.deepcopy(child)
    original_events = analyze(candidate)[1]
    collected = []
    results = []
    for ci,indexes in enumerate(bychunk):
        assert indexes and indexes==list(range(indexes[0],indexes[-1]+1))
        owner = owners[ci]
        source_role = physical[owner['index']]
        fragment = ET.Element('score-partwise',current.attrib)
        for child in current:
            if child.tag not in ['part','part-list']:
                fragment.append(copy.deepcopy(child))
        fragment.append(copy.deepcopy(current.find('part-list')))
        part = ET.SubElement(fragment,'part',current.find('part').attrib)
        original_nodes = []
        for mi in indexes:
            m = copy.deepcopy(measures[mi])
            original_nodes.append(ET.tostring(m))
            part.append(m)
        # Restore the owning merged document's inherited state, without guessing
        # missing clefs/time signatures or changing a note/rest/clock node.
        injected = ET.Element('attributes')
        order = ['divisions','key','time','staves','part-symbol','clef','staff-details','transpose']
        for _,child in sorted(before_states[indexes[0]].items(),key=lambda kv:order.index(kv[0][0])):
            injected.append(copy.deepcopy(child))
        if len(injected):
            part[0].insert(0,injected)
        target = output/f'system-{source_role["system"]+1:02}-part-{source_role["part_slot"]+1:02}.musicxml'
        ET.ElementTree(fragment).write(target,encoding='utf-8',xml_declaration=True)
        schema().assertValid(etree.parse(str(target)))
        events = analyze(target)[1]
        for event in events:
            event['measure_index'] = indexes[event['measure_index']-1]+1
        expected = [e for e in original_events if e['measure_index'] in {i+1 for i in indexes}]
        assert events==expected, 'A recovered fragment changed an existing music event'
        collected.extend(events)
        if len(injected):
            part[0].remove(injected)
        assert [ET.tostring(m)for m in part]==original_nodes
        results.append({'source':source_role,'chunk':ci,'geometry':owner,
                        'source_measure_indices':[i+1 for i in indexes],
                        'events':len(events),'path':str(target.resolve()),'sha256':sha(target),
                        'inherited_layout_and_meter_verified':False,
                        'cross_fragment_tie_semantics_verified':False})
    assert sorted(collected,key=lambda e:(e['measure_index'],original_events.index(e)))==original_events
    audit = {'fragments':results,'every_note_rest_owned_once':True,
             'original_measure_nodes_preserved':True,'all_fragments_schema_valid':True,
             'musical_events_preserved':True,'complete_synchronized_score':False,
             'cross_system_role_identity_verified':False,'whole_score_correctness_verified':False,
             'inputs':[{'path':str(p.resolve()),'sha256':sha(p)}for p in
                       [case/'source.musicxml',case/'tokens.json',case/'systems.json',candidate]]}
    (output/'audit.json').write_text(json.dumps(audit,indent=2))
    return audit
