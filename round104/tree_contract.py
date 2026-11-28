"""Require every non-tie/slur XML field to survive a tie-context revision."""
import copy
from xml.etree import ElementTree as E


def canonical(node):
    return (node.tag, tuple(sorted(node.attrib.items())), (node.text or '').strip(),
            tuple(canonical(child) for child in node))


def without_curve_semantics(root):
    root = copy.deepcopy(root)
    for note in root.findall('.//note'):
        for tie in list(note.findall('tie')): note.remove(tie)
        notations = note.find('notations')
        if notations is None: continue
        for mark in list(notations):
            if mark.tag in ['slur', 'tied']: notations.remove(mark)
        if not len(notations): note.remove(notations)
    return root


def require_only_curve_delta(before, after):
    a = E.fromstring(before); b = E.fromstring(after)
    if canonical(without_curve_semantics(a)) != canonical(without_curve_semantics(b)):
        raise ValueError('Tie revision unexpectedly changed other score XML')
