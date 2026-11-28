"""Exclude explicit performer roles while retaining parenthesized sung syllables."""
import copy
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'round72'))
from source_lyric_export import characters as owning

def characters(row):
    result=copy.deepcopy(row)
    source=[c for segment in result['segments']for c in segment['characters']]
    skip=set();opening=None
    for i,c in enumerate(source):
        if c['text']in ['(','（']:opening=i
        elif c['text']in [')','）']and opening is not None:
            content=''.join(v['text']for v in source[opening+1:i])
            if content in ['男','女']:skip.update(id(v)for v in source[opening:i+1])
            opening=None
    for s in result['segments']:s['characters']=[c for c in s['characters']if id(c)not in skip]
    return owning(result)
