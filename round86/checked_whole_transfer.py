"""Require target/source key agreement before transferring a missing pitch."""
from source_whole_seconds import repair as source_repair


def repair(root,owners,proposals,native=None):
    approved=[]
    for proposal in proposals:
        def matches(symbol):
            return[o for o in owners if o.get('proof')and o['proof']['symbol_index']==symbol and o['proof'].get('source_staff_index')==proposal['source_staff']]
        if matches(proposal['member_symbol']):
            approved.append(proposal);continue
        roots=matches(proposal['root_symbol']);context=proposal.get('source_context')
        if len(roots)!=1 or context is None:continue
        owner=roots[0];part=root.findall('part')[owner['part']-1]
        key=None
        for measure in part.findall('measure')[:owner['measure']]:
            for k in measure.findall('attributes/key'):
                if k.get('number')in [None,owner['staff']]:key=int(k.findtext('fifths'))
        if key==context['key']:approved.append(proposal)
    return source_repair(root,owners,approved,native)
