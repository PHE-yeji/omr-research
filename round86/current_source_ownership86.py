"""Compose actual source identities through the restored whole-note member."""
import importlib.util
import copy
import json
import xml.etree.ElementTree as E
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('round82_base_ownership',ROOT/'round82/current_source_ownership.py')
base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)


def provenance(folder):
    old=base.provenance(folder)
    audit=json.loads((ROOT/'round86/final-candidates-v3'/folder/'audit.json').read_text(encoding='utf-8'))
    restored={}
    for c in audit['changes']:
        if c['kind']!='restore_clipped_member':continue
        source=c['new_member_source_identity'];node=E.fromstring(c['new_member_xml'])
        proof=dict(symbol_index=source['symbol_index'],kind='note',source_staff_index=source['source_staff'],
                   source_box=source['source_box'],native_restored_after_source_gated_attachment=True,
                   not_emitted_in_original_native_export=True,
                   written_event={k:node.findtext(path,default)for k,path,default in [('step','pitch/step',''),('octave','pitch/octave',''),('alter','pitch/alter','0'),('typ','type',''),('voice','voice','1')]})
        record=dict(part=c['part'],measure=c['measure'],staff=c['staff'],voice=c['voice'],pitched=True,proof=proof)
        restored.setdefault(c['root_old_ordinal'],[]).append(record)
    result=[]
    for i,owner in enumerate(old):
        result.append(copy.deepcopy(owner))
        result.extend(copy.deepcopy(restored.get(i,[])))
    for i,r in enumerate(result):r['note_ordinal_with_rests']=i
    count=len(E.parse(ROOT/'round86/final-candidates-v3'/folder/'candidate.musicxml').getroot().findall('.//note'))
    assert len(result)==count,'Restored source owner columns do not match actual current nodes'
    return result
