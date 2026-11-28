import copy,hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round38';UN=ROOT/'round34/unseen-new-work';sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'round34'),str(ROOT/'round35'),str(ROOT/'round9')]
from homr_xml_boundaries import apply as boundaries
from source_volta_close import detect as volta_plan,apply as volta_apply
from evaluation_helpers import compare,analyze
from run_checks import schema
from lxml import etree
raw=OUT/'page1-alternating-development.musicxml';page=OUT/'page1-shared-boundaries.musicxml';b=boundaries(raw,page,homr_forward_repeat_convention=True);run=ROOT/'round36/entrypoint-final';case=run/'baseline/page-01';p=volta_plan(case/'source.png',case/'segmentation.json',case/'tokens.json',case/'source.musicxml',page,b['measure_maps'][1]);assert len(p['proposals'])==1;vpage=OUT/'page1-shared-and-volta.musicxml';volta_apply(p,page,case/'source.png',vpage)
results={}
for mode,first in [('shared_only',page),('shared_and_volta',vpage)]:
    paths=[first]+[ROOT/f'round37/page-{i:02}-final-development.musicxml'for i in [2,3,4]];root=ET.parse(first).getroot();part=root.find('part');part[:]=[];offset=0
    for path in paths:
        mm=ET.parse(path).findall('part/measure')
        for j,m in enumerate(mm,1):n=copy.deepcopy(m);n.set('number',str(offset+j));part.append(n)
        offset+=len(mm)
    assembled=OUT/(mode+'-assembled.musicxml');ET.ElementTree(root).write(assembled,encoding='utf-8',xml_declaration=True);schema().assertValid(etree.parse(str(assembled)));r=compare(UN/'evaluation-only-publisher.musicxml',assembled);r.update(post_reference_development_not_first=True,shared_source_role_added_without_reference=True,not_integrated=True,general_goal_complete=False);(OUT/(mode+'-evaluation.json')).write_text(json.dumps(r,indent=2));results[mode]={'strict':r['strict'],'native_per_bar':r['native_per_bar'],'whole_native':{k:v for k,v in r['native_whole_document'].items()if k not in ['missing','extra']},'source12':r['rows'][11]}
seal=json.loads((UN/'all-pages-first-inference-seal.json').read_text());assert all(hashlib.sha256(Path(r['candidate']).read_bytes()).hexdigest()==r['candidate_sha256']for r in seal['pages']);(OUT/'comparison-summary.json').write_text(json.dumps(results,indent=2));print(json.dumps(results,indent=2))
