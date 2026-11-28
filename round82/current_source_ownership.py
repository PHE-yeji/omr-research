"""Compose native and independently recovered source owners through every stage."""
import copy
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))

def independent_owner(p,head,stage,ordinal):
    x,y=head['center'];w,h=head['size']
    return {'note_ordinal_with_rests':ordinal,'part':p['part'],'measure':p['measure'],'staff':p['staff'],'voice':p['voice'],'pitched':True,
        'proof':{'symbol_index':-(stage*1000000+ordinal+1),'kind':'note','source_staff_index':p['owning_source_staff'],
            'source_box':[x-w/2,y-h/2,x+w/2,y+h/2],'independent_source_recovery':True,'source_independent_head':head,'reference_used':False}}

def provenance(folder):
    source=load(ROOT/'round73/source-provenance-v1'/folder/'provenance.json');assert source['exact_original_tree_replay']and source['every_emitted_pitch_has_source_identity']
    removed={int(i)for i,r in load(ROOT/'round74/combined-candidates-v2'/folder/'audit.json')['synthetic_tail_changes'].items()if r['remove']}
    owners=[copy.deepcopy(r)for i,r in enumerate(source['notes'])if i not in removed]
    for stage in [78,79,80,81,82]:
        sub='music-candidates-v1'if stage==82 else'music-recovery-v1';a=load(ROOT/f'round{stage}'/sub/folder/'audit.json');added={}
        if stage==82:
            for r in a['new_notes']:
                p=r['source_proof'];added[r['new_ordinal']]={'part':p['part'],'measure':p['measure'],'staff':p['staff'],'voice':p['voice'],'pitched':p['pitched'],'proof':p['proof']}
        else:
            for r in a['insertions']:
                p=r['proposal']
                if stage==81:
                    for ordinal,body in zip(r['new_note_ordinals'],p['bodies']):added[ordinal]=independent_owner(p,body['head'],stage,ordinal)
                else:
                    ordinal=r['new_note_ordinal'];added[ordinal]=independent_owner(p,p['independent_head'],stage,ordinal)
        owners=[copy.deepcopy(owners[r['old_ordinal']])if r['old_ordinal']is not None else copy.deepcopy(added[r['new_ordinal']])for r in a['lineage']]
    for i,r in enumerate(owners):r['note_ordinal_with_rests']=i
    assert all(r.get('proof')and r['proof'].get('source_box')for r in owners if r['pitched'])
    return owners
