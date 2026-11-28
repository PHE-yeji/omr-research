"""Extend only the known homr initial-header scaffolding transaction."""
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round34';OUT.mkdir(exist_ok=True)
frozen=json.loads((ROOT/'round33/stack-final-frozen.json').read_text());assert all(hashlib.sha256(Path(r['path']).read_bytes()).hexdigest()==r['sha256']for r in frozen)
source=(ROOT/'scripts/homr_xml_boundaries.py').read_text(encoding='utf-8')
helper='''def known_initial_header(measures,index,known_homr):
    """Recognize an untimed initial header separated by homr repeatStart.

    Never shift divisions/time in an arbitrary interior or incomplete empty
    measure. A full initial header, actual following notes and the exact
    known homr forward-repeat boundary are all required.
    """
    if not known_homr or index!=0 or len(measures)<2:return False
    first,next_measure=measures[:2]
    if not list(first)or any(c.tag not in ['attributes','print']for c in first):return False
    if any(k!='number'for k in first.attrib):return False
    if not next_measure.findall('note'):return False
    forward=[b for b in next_measure.findall('barline')if b.find('repeat')is not None and b.find('repeat').get('direction')=='forward']
    if len(forward)!=1 or len(forward[0])!=1:return False
    allowed={'divisions','key','time','staves','part-symbol','clef'}
    nodes=[n for a in first.findall('attributes')for n in a]
    keys=[(n.tag,n.get('number',''))for n in nodes]
    if not nodes or any(n.tag not in allowed for n in nodes)or len(set(keys))!=len(keys):return False
    tags={n.tag for n in nodes}
    if not {'divisions','time','staves','clef'}<=tags:return False
    try:
        divisions=int(first.findtext('attributes/divisions'));staves=int(first.findtext('attributes/staves'))
        if divisions<=0 or staves<=0:return False
    except (ValueError,TypeError):return False
    original={k:canonical(n)for k,n in zip(keys,nodes)}
    following=[n for a in next_measure.findall('attributes')for n in a]
    if any((n.tag,n.get('number',''))in original and canonical(n)!=original[n.tag,n.get('number','')]for n in following):return False
    return True

'''
source=source.replace('def repair_tree(original,*,homr_forward_repeat_convention=False):',helper+'def repair_tree(original,*,homr_forward_repeat_convention=False):')
needle="            if any(c.tag=='attributes'and(any(n.tag not in ['key','clef']for n in c)or not len(c))for c in children):"
assert source.count(needle)==1
source=source.replace(needle,"            initial_header=known_initial_header(measures,i,homr_forward_repeat_convention)\n"+needle.replace('if any(','if not initial_header and any(',1))
target=OUT/'header_boundaries.py';assert not target.exists();target.write_text(source,encoding='utf-8');print('Created conservative initial-header prototype.')
