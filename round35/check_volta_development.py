import copy,hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round35';UN=ROOT/'round34/unseen-new-work';sys.path[:0]=[str(ROOT/'round34'),str(ROOT/'round9')]
from evaluation_helpers import compare,analyze
from run_checks import schema
from lxml import etree
seal=json.loads((UN/'all-pages-first-inference-seal.json').read_text());paths=[OUT/'mendelssohn-page1-volta.musicxml']+[Path(r['candidate'])for r in seal['pages'][1:]];root=ET.parse(paths[0]).getroot();part=root.find('part');part[:]=[];offset=0;expected=[]
for p in paths:
    mm=ET.parse(p).findall('part/measure')
    for j,m in enumerate(mm,1):n=copy.deepcopy(m);n.set('number',str(offset+j));part.append(n)
    expected.extend({**n,'measure_index':offset+n['measure_index'],'measure_label':str(offset+n['measure_index'])}for n in analyze(p)[1]);offset+=len(mm)
candidate=OUT/'assembled-volta-development.musicxml';ET.ElementTree(root).write(candidate,encoding='utf-8',xml_declaration=True);assert analyze(candidate)[1]==expected and analyze(candidate)[1]==analyze(UN/'assembled-first-candidate.musicxml')[1];schema().assertValid(etree.parse(str(candidate)));result=compare(UN/'evaluation-only-publisher.musicxml',candidate)
assert all(hashlib.sha256(Path(r['candidate']).read_bytes()).hexdigest()==r['candidate_sha256']for r in seal['pages'])
result.update(post_reference_development_not_unseen=True,only_one_source_supported_ending_added=True,all_note_rest_events_unchanged=True,sealed_all4_preserved=True,general_goal_complete=False)
(OUT/'volta-development-evaluation.json').write_text(json.dumps(result,indent=2));print(json.dumps({'strict':result['strict'],'native_per_bar':result['native_per_bar'],'whole_native':{k:v for k,v in result['native_whole_document'].items()if k not in ['missing','extra']}},indent=2))
