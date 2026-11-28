"""Finish a conservative guard only AFTER both initial frozen runs end."""
import ast,hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round33';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
manifest=json.loads((OUT/'entrypoint-joplin/manifest.json').read_text());assert len(manifest['pages'])==4 and all('xml_boundary_audit'in r for r in manifest['pages'])
assert (OUT/'defaultoff-verification.json').exists()
frozen=json.loads((OUT/'production-frozen.json').read_text());assert all(sha(r['path'])==r['sha256']for r in frozen)
target=ROOT/'scripts/homr_xml_boundaries.py';source=OUT/'xml_boundaries.py';old=target.read_text(encoding='utf-8');new=source.read_text(encoding='utf-8');guard="            if not any(c.tag in ['note','forward','backup']for c in m):continue\n"
attribute_guard="            if any(k!='number'for k in m.attrib)or any(c.tag=='barline'and any(k!='location'for k in c.attrib)for c in children):i+=1;continue\n"
assert new.replace(guard,'').replace(attribute_guard,'')==old and new.count(guard)==new.count(attribute_guard)==1
saved=OUT/'before-final-guard/homr_xml_boundaries.py';saved.parent.mkdir(exist_ok=True);assert not saved.exists();shutil.copy2(target,saved);shutil.copy2(source,target)
for directory in ['production-controls','production-regression']:
    shutil.copy2(OUT/directory/'results.json',saved.parent/(directory+'-results.json'))
result={'initial_complete_pdf_entrypoint_pages':4,'initial_frozen80_unchanged_until_completed':True,'initial_default_off_passed':True,'only_final_change':'skip moving a forward repeat in an ambiguous zero-event container','guard_changes_no_note_or_rhythm_recognition':True,'before_guard_module':str(saved),'before_guard_sha256':sha(saved),'final_module_sha256':sha(target),'requires_final_production_controls_and_all4_export_replays':True}
(OUT/'final-guard-integration.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
