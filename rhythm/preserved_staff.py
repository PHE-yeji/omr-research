"""Copy a non-reconstructed staff without flattening chords or voices.

This preserves baseline events, not a claim that their recognition is correct.
Absolute onsets come from the source XML cursor, including backup/forward,
chord membership and grace-note zero duration. No pitches are supplied here.
"""
import copy
import xml.etree.ElementTree as ET
from fractions import Fraction


def capture(root, targets, reconstructed):
    result={};division=1;clefs={}
    for mi,measure in enumerate(root.find('part').findall('measure'),1):
        cursor=Fraction(0);last=Fraction(0);events={'1':[],'2':[]}
        initial={k:copy.deepcopy(v) for k,v in clefs.items()}
        for order,child in enumerate(measure):
            if child.tag=='attributes':
                if child.findtext('divisions'):division=int(child.findtext('divisions'))
                for c in child.findall('clef'):
                    staff=c.get('number','1');clefs[staff]=copy.deepcopy(c)
                    aa=ET.Element('attributes');aa.append(copy.deepcopy(c))
                    if staff in events:events[staff].append({'onset':str(cursor),'kind':'attributes','node_xml':ET.tostring(aa,encoding='unicode'),'source_order':order})
            elif child.tag in ['backup','forward']:
                d=Fraction(int(child.findtext('duration','0')),division)
                cursor+=d*(-1 if child.tag=='backup' else 1)
            elif child.tag=='note':
                chord=child.find('chord') is not None;grace=child.find('grace') is not None
                onset=last if chord else cursor
                if not chord:last=onset
                duration=Fraction(int(child.findtext('duration','0')),division)
                staff=child.findtext('staff','1')
                if staff in events:events[staff].append({'onset':str(onset),'duration':str(duration),'kind':'note',
                      'chord':chord,'grace':grace,'node_xml':ET.tostring(child,encoding='unicode'),'source_order':order})
                if not chord and not grace:cursor+=duration
            elif child.tag in ['direction','harmony']:
                staff=child.findtext('staff','1')
                if staff in events:events[staff].append({'onset':str(cursor),'kind':child.tag,
                      'node_xml':ET.tostring(child,encoding='unicode'),'source_order':order})
        if mi in targets:
            for staff,stream in events.items():
                if staff in reconstructed.get(mi,set()):continue
                result[f'{mi}:{staff}']={'measure':mi,'staff':staff,'events':stream,
                    'initial_clef_xml':ET.tostring(initial[staff],encoding='unicode') if staff in initial else None,
                    'musical_accuracy_source_checked':False,'policy':'unaltered_baseline_staff_onsets_voices_chords'}
    return result


def scale_time(node, factor):
    if factor==1:return node
    for e in node.iter():
        if e.tag in ['duration','offset','divisions'] and e.text:
            value=Fraction(e.text)*factor
            e.text=str(value.numerator) if value.denominator==1 else str(float(value))
    return node


def emit(measure, stream, division, scale=1):
    cursor=Fraction(0);endpoint=Fraction(0);audit=[];last_root=None
    for e in stream['events']:
        node=scale_time(ET.fromstring(e['node_xml']),scale);onset=Fraction(e['onset'])
        if e['kind']=='note' and e['chord']:
            if last_root is None or onset!=last_root:
                raise ValueError('Preserved chord has no preceding root at its original onset')
        else:
            shift=onset-cursor
            if shift:
                value=abs(shift)*division
                if value.denominator!=1:raise ValueError('Preserved staff onset cannot be represented')
                move=ET.SubElement(measure,'forward' if shift>0 else 'backup')
                ET.SubElement(move,'duration').text=str(int(value));cursor=onset
        measure.append(node)
        if e['kind']=='note':
            if not e['chord']:last_root=onset
            if not e['grace']:
                endpoint=max(endpoint,onset+Fraction(e['duration']))
                if not e['chord']:cursor+=Fraction(e['duration'])
        audit.append({k:v for k,v in e.items() if k!='node_xml'})
    return cursor,endpoint,audit
