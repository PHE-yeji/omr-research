"""Exclude complete parenthesized performer labels, retaining sung text."""
import copy
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'round77'))
from source_lyric_characters import characters as original


def characters(row):
    result = copy.deepcopy(row)
    tokens = [c for segment in result['segments'] for c in segment['characters']]
    opening, removed = None, set()
    for i, token in enumerate(tokens):
        if token['text'] in ['(', '（']:
            opening = i
        elif token['text'] in [')', '）'] and opening is not None:
            text = ''.join(t['text'] for t in tokens[opening + 1:i]).strip()
            # Only an entire role expression is removed; a sung interjection
            # such as (呦) and arbitrary parenthesized words stay available.
            role = re.fullmatch(r'(?:[男女童](?:[、,，及和与]?[男女童])*[高中低]?(?:声|声部)?(?:独唱|齐唱|合唱|领唱|独|齐)?|'
                                r'[高中低]音(?:声部)?|合唱|齐唱|独唱|领唱|合|齐|独|领|'
                                r'第[一二三四五六七八九十0-9]+遍)', text)
            if role:
                removed.update(id(t) for t in tokens[opening:i + 1])
            opening = None
    for segment in result['segments']:
        segment['characters'] = [t for t in segment['characters'] if id(t) not in removed]
    return original(result)
