"""Complete a retained comparison after schema-only pitch child ordering."""
import argparse,hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'experimental'),str(R/'scripts'),str(R/'rhythm'),str(R/'round9')]
from run_checks import schema
from lxml import etree
ap=argparse.ArgumentParser();ap.add_argument('--failed-run',type=Path,required=True);ap.add_argument('--baseline',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(exist_ok=False);load=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();input=a.failed_run/'candidate.musicxml';before=sha(input);tree=ET.parse(input)
def semantic(node):return (node.tag,tuple(sorted(node.attrib.items())),(node.text or '').strip(),tuple(sorted(semantic(c)for c in node)))
unchanged=[semantic(n)for n in tree.findall('part/measure/note')];changes=[]
for i,p in enumerate(tree.findall('part/measure/note/pitch')):
 tags=[c.tag for c in p];p[:]=sorted(p,key=lambda c:['step','alter','octave'].index(c.tag))
 if tags!=[c.tag for c in p]:changes.append({'note_ordinal':i,'before':tags,'after':[c.tag for c in p]})
assert unchanged==[semantic(n)for n in tree.findall('part/measure/note')];target=a.out/'candidate.musicxml';tree.write(target,encoding='utf-8',xml_declaration=True);schema().assertValid(etree.parse(str(target)));assert sha(input)==before
baseline=load(a.baseline/'manifest.json');inputs=[]
for q in baseline['pages']:
 p=Path(q['directory'])/'source.musicxml';inputs.append({'path':str(p),'sha256':sha(p)})
record={'candidate':str(target.resolve()),'candidate_sha256':sha(target),'complete_pages':len(baseline['pages']),'source_pdf':baseline['source'],'source_inputs':inputs,'all_initial_model_outputs_unchanged':True,'same_prefix_and_generator_not_stock_upstream_homr':True,'source_note_pitch_clock_repair_steps_not_applied':True,'same_document_context_boundary_volta_tie_assembly':True,'reference_not_opened':True,'schema_only_reordering':{'attributes_and_notes_audit':str((a.failed_run/'schema-child-order-audit.json').resolve()),'pitch_child_changes':changes,'all_note_order_and_recursive_values_unchanged':True,'retained_previous_invalid_candidate':str(input.resolve()),'previous_invalid_candidate_sha256':before}};(a.out/'manifest.json').write_text(json.dumps(record,indent=2));print('Completed schema-valid initial-model comparison; no note values altered')
