"""Recover source-symbol ownership only after exact owning-writer replay."""
import dataclasses
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'round73/copisteria-source/src'))
from copisteria import front,read,write

load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))

def reading(case):
    case=Path(case)
    saved=load(case/'layout.json')
    symbols=[]
    for record in saved['syms']:
        symbol={**record,'post':{int(k):v for k,v in record['post'].items()}}
        symbols.append(front.Sym(**symbol))
    layout=front.Layout(**{**saved,'syms':symbols,
        'staves':[front.Staff(**s)for s in saved['staves']],
        'systems':[front.System(**s)for s in saved['systems']]})
    tokens={int(k):v for k,v in load(case/'source.reading.json')['tokens'].items()}
    return read.Reading(layout=layout,tok=tokens)

def replay(case):
    case=Path(case)
    rd=reading(case)
    owning=write._note
    captured=[]
    def tagged(measure,event,*args,**kwargs):
        result=owning(measure,event,*args,**kwargs)
        node=measure.findall('note')[-1]
        node.set('copisteria-source-proof',str(len(captured)))
        symbol=rd.layout.syms[event.si]if 0<=event.si<len(rd.layout.syms)else None
        captured.append({'symbol_index':event.si,'kind':event.kind,
            'source_staff_index':symbol.staff if symbol is not None else None,
            'source_box':list(symbol.box)if symbol is not None else None,
            'written_event':{k:str(getattr(event,k))for k in ['step','octave','alter','typ','dots','voice','chord','grace','dur','x']}})
        return result
    try:
        write._note=tagged
        xml=write.write(rd)
    finally:
        write._note=owning
    replayed=ET.fromstring(xml)
    original=ET.parse(case/'source.musicxml').getroot()
    notes=[]
    ordinal=0
    for pi,part in enumerate(replayed.findall('part'),1):
        for mi,measure in enumerate(part.findall('measure'),1):
            for node in measure.findall('note'):
                tag=node.attrib.pop('copisteria-source-proof',None)
                proof=None if tag is None else captured[int(tag)]
                notes.append({'note_ordinal_with_rests':ordinal,'part':pi,'measure':mi,
                              'staff':node.findtext('staff','1'),'voice':node.findtext('voice','1'),
                              'pitched':node.find('pitch')is not None,'proof':proof})
                ordinal+=1
    assert ET.tostring(replayed)==ET.tostring(original),'Owning-writer replay does not exactly match original'
    assert all(n['proof']is not None for n in notes if n['pitched']), 'Unowned emitted pitch'
    return {'case':str(case.resolve()),'exact_original_tree_replay':True,
            'every_emitted_pitch_has_source_identity':True,'notes':notes}
