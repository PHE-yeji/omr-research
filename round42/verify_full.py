import copy,hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round42';sys.path[:0]=[str(ROOT/'round34'),str(ROOT/'round9')]
from evaluation_helpers import compare,analyze
from run_checks import schema
from lxml import etree
load=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();frozen=load(OUT/'production-frozen.json');assert len(frozen)==105 and all(sha(r['path'])==r['sha256']for r in frozen);manifest=load(OUT/'entrypoint-final/manifest.json');old=load(ROOT/'round41/entrypoint-final/manifest.json');assert len(manifest['pages'])==4 and manifest['source_paired_clock_enabled'];rows=[]
for page,(r,previous)in enumerate(zip(manifest['pages'],old['pages']),1):
    path=Path(r['candidate']);schema().assertValid(etree.parse(str(path)));assert r['source_paired_clock_measures']==([9]if page==3 else[])
    if page!=3:assert path.read_bytes()==Path(previous['candidate']).read_bytes()
    rows.append({'page':page,'candidate':str(path),'sha256':sha(path),'source_paired_clock_measures':r['source_paired_clock_measures'],'bytes_match_previous_round':path.read_bytes()==Path(previous['candidate']).read_bytes()})
root=ET.parse(rows[0]['candidate']).getroot();part=root.find('part');part[:]=[];offset=0;expected=[]
for r in rows:
    p=Path(r['candidate']);mm=ET.parse(p).findall('part/measure')
    for j,m in enumerate(mm,1):n=copy.deepcopy(m);n.set('number',str(offset+j));part.append(n)
    expected.extend({**e,'measure_index':offset+e['measure_index'],'measure_label':str(offset+e['measure_index'])}for e in analyze(p)[1]);offset+=len(mm)
target=OUT/'full-entrypoint-assembled.musicxml';ET.ElementTree(root).write(target,encoding='utf-8',xml_declaration=True);assert analyze(target)[1]==expected;development=OUT/'assembled-development.musicxml';assert analyze(target)[1]==analyze(development)[1];assert ET.tostring(ET.parse(target).getroot())==ET.tostring(ET.parse(development).getroot());result=compare(ROOT/'round34/unseen-new-work/evaluation-only-publisher.musicxml',target);assert result['strict']=={'expected':1103,'observed':1103,'matches':1095,'reference_bars':50,'candidate_bars':50,'complete_bars':49,'full_equal':False};assert result['native_whole_document']['matches']==1371 and result['native_whole_document']['observed']==1382;assert next(r for r in result['rows']if r['source_label']=='42')['strict_complete'];result.update(actual_complete_pdf_pages=4,all105_production_files_unchanged=True,actual_output_matches_independent_development_xml=True,other3_pages_bytes_match_round41=True,rows_provenance=rows,post_reference_development_not_unseen=True,general_goal_complete=False,candidate=str(target),candidate_sha256=sha(target));(OUT/'full-entrypoint-verification.json').write_text(json.dumps(result,indent=2));print(json.dumps({'strict':result['strict'],'native_per_bar':result['native_per_bar'],'whole_native':{k:v for k,v in result['native_whole_document'].items()if k not in ['missing','extra']},'actual4_pages_verified':True},indent=2))
