"""Evaluate development after source-only reconstruction, keeping first seal."""
import copy,hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round36';UN=ROOT/'round34/unseen-new-work';sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'round34'),str(ROOT/'round35'),str(ROOT/'round9')]
from homr_xml_boundaries import apply as boundaries
from source_volta_close import detect as volta_plan,apply as volta_apply
from evaluation_helpers import compare,analyze
from run_checks import schema
from lxml import etree
validator=schema();raw=OUT/'page1-alternating-development.musicxml';validator.assertValid(etree.parse(str(raw)));page=OUT/'page1-boundaries-development.musicxml';boundary_audit=boundaries(raw,page,homr_forward_repeat_convention=True);validator.assertValid(etree.parse(str(page)));manifest=json.loads((UN/'first-inference/manifest.json').read_text());case=Path(manifest['pages'][0]['case']);p=volta_plan(case/'source.png',case/'segmentation.json',case/'tokens.json',case/'source.musicxml',page,boundary_audit['measure_maps'][1]);assert len(p['proposals'])==1;final_page=OUT/'page1-clock-and-volta.musicxml';volta_apply(p,page,case/'source.png',final_page);validator.assertValid(etree.parse(str(final_page)));(OUT/'clock-boundary-audit.json').write_text(json.dumps(boundary_audit,indent=2));(OUT/'clock-volta-plan.json').write_text(json.dumps(p,indent=2))
for label,first in [('clock_only',page),('clock_and_volta',final_page)]:
    paths=[first]+[Path(r['candidate'])for r in manifest['pages'][1:]];root=ET.parse(first).getroot();part=root.find('part');part[:]=[];offset=0;expected=[]
    for file in paths:
        mm=ET.parse(file).findall('part/measure')
        for j,m in enumerate(mm,1):n=copy.deepcopy(m);n.set('number',str(offset+j));part.append(n)
        expected.extend({**n,'measure_index':offset+n['measure_index'],'measure_label':str(offset+n['measure_index'])}for n in analyze(file)[1]);offset+=len(mm)
    assembled=OUT/(label+'-assembled.musicxml');ET.ElementTree(root).write(assembled,encoding='utf-8',xml_declaration=True);assert analyze(assembled)[1]==expected;validator.assertValid(etree.parse(str(assembled)));result=compare(UN/'evaluation-only-publisher.musicxml',assembled);result.update(post_reference_development_not_first=True,source_clock_proved_without_reference=True,both_original_first_pages_and_inference_stack_preserved=True,source_candidate=str(assembled),general_goal_complete=False);(OUT/(label+'-evaluation.json')).write_text(json.dumps(result,indent=2));print(json.dumps({'mode':label,'strict':result['strict'],'native_per_bar':result['native_per_bar'],'whole_native':{k:v for k,v in result['native_whole_document'].items()if k not in ['missing','extra']},'remaining':[(r['source_label'],r['strict_matches'],r['expected'])for r in result['rows']if not r['strict_complete']]},indent=2))
seal=json.loads((UN/'all-pages-first-inference-seal.json').read_text());assert all(hashlib.sha256(Path(r['candidate']).read_bytes()).hexdigest()==r['candidate_sha256']for r in seal['pages']);frozen=json.loads((UN/'frozen-before-acquisition.json').read_text())
for record in frozen:
    path=Path(record['path']);actual=OUT/'before-integration/run_free_cadenza.py'if path==ROOT/'run_free_cadenza.py'and(OUT/'before-integration/run_free_cadenza.py').exists()else path
    assert hashlib.sha256(actual.read_bytes()).hexdigest()==record['sha256']
