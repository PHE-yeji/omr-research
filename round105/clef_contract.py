"""Reject score changes outside pitch and clef fields after context revision."""
import copy
from xml.etree import ElementTree as E


def canonical(node):
    return(node.tag,tuple(sorted(node.attrib.items())),(node.text or '').strip(),tuple(canonical(c)for c in node))


def without_pitch_clef(root):
    root=copy.deepcopy(root)
    for note in root.findall('.//note'):
        for pitch in note.findall('pitch'):note.remove(pitch)
    for measure in root.findall('part/measure'):
        for attrs in list(measure.findall('attributes')):
            for clef in list(attrs.findall('clef')):attrs.remove(clef)
            if not len(attrs):measure.remove(attrs)
    return root


def require_only_pitch_clef_delta(before,after):
    if canonical(without_pitch_clef(E.fromstring(before)))!=canonical(without_pitch_clef(E.fromstring(after))):
        raise ValueError('Clef context revision changed score fields outside pitch/clef')
