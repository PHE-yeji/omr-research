import copy,hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round36';sys.path[:0]=[str(ROOT/'round34'),str(ROOT/'round9')]
from evaluation_helpers import compare,analyze
from run_checks import schema
from lxml import etree
load=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();manifest=load(OUT/'entrypoint-final/manifest.json');old=load(ROOT/'round34/unseen-new-work/first-inference/manifest.json');frozen=load(OUT/'production-frozen.json');assert len(frozen)==83 and all(sha(r['path'])==r['sha256']for r in frozen);assert len(manifest['pages'])==4 and manifest['source_alternating_clock_enabled'];rows=[];validator=schema()
for page,(r,b)in enumerate(zip(manifest['pages'],old['pages']),1):
    path=Path(r['candidate']);validator.assertValid(etree.parse(str(path)));assert r['candidate_sha256']==sha(path)
    if page==1:assert path.read_bytes()==(OUT/'page1-boundaries-development.musicxml').read_bytes()and r['source_alternating_clock_measures']==[15,16]
    else:assert path.read_bytes()==Path(b['candidate']).read_bytes()and not r['source_alternating_clock_measures']
    rows.append({'page':page,'candidate':str(path),'sha256':sha(path),'matches_expected_bytes':True,'changed_final_measures':r['source_alternating_clock_measures']})
root=ET.parse(rows[0]['candidate']).getroot();part=root.find('part');part[:]=[];offset=0;expected=[]
for r in rows:
    mm=ET.parse(r['candidate']).findall('part/measure')
    for j,m in enumerate(mm,1):n=copy.deepcopy(m);n.set('number',str(offset+j));part.append(n)
    expected.extend({**n,'measure_index':offset+n['measure_index'],'measure_label':str(offset+n['measure_index'])}for n in analyze(Path(r['candidate']))[1]);offset+=len(mm)
candidate=OUT/'full-entrypoint-assembled.musicxml';ET.ElementTree(root).write(candidate,encoding='utf-8',xml_declaration=True);assert analyze(candidate)[1]==expected;validator.assertValid(etree.parse(str(candidate)));dev=OUT/'clock_only-assembled.musicxml';assert candidate.read_bytes()==dev.read_bytes();evaluation=compare(ROOT/'round34/unseen-new-work/evaluation-only-publisher.musicxml',candidate);assert evaluation['strict']['matches']==1060 and evaluation['native_per_bar']['matches']==1061
result={'actual_complete_pdf_pages':4,'frozen83_files_unchanged':True,'actual_page1_matches_prototype_export_and_boundaries':True,'other3_pages_bytes_unchanged':True,'actual_whole_assembled_matches_development_bytes':True,'strict':evaluation['strict'],'native_per_bar':evaluation['native_per_bar'],'whole_native':{k:v for k,v in evaluation['native_whole_document'].items()if k not in ['missing','extra']},'all_pages_schema_valid':True,'rows':rows};(OUT/'full-entrypoint-verification.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
