import copy,hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round38';sys.path[:0]=[str(ROOT/'round34'),str(ROOT/'round9')]
from evaluation_helpers import compare,analyze
from run_checks import schema
from lxml import etree
load=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();frozen=load(OUT/'production-frozen.json');assert len(frozen)==89 and all(sha(r['path'])==r['sha256']for r in frozen);manifest=load(OUT/'entrypoint-final/manifest.json');assert len(manifest['pages'])==4 and manifest['source_shared_clock_enabled']and manifest['source_volta_close_enabled'];rows=[]
for page,row in enumerate(manifest['pages'],1):
    p=Path(row['candidate']);schema().assertValid(etree.parse(str(p)));expected=OUT/'page1-shared-and-volta.musicxml'if page==1 else ROOT/f'round37/page-{page:02}-final-development.musicxml';assert p.read_bytes()==expected.read_bytes();rows.append({'page':page,'candidate':str(p),'sha256':sha(p),'matches_independent_development_bytes':True,'shared_role_measures':row['source_shared_clock_measures'],'volta_closed_measures':row['source_volta_closed_measures'],'physical_staff_measures':row['source_physical_staff_measures']})
assert rows[0]['shared_role_measures']==[12]and rows[0]['volta_closed_measures']==[16]and all(not r['shared_role_measures']and not r['volta_closed_measures']for r in rows[1:])
root=ET.parse(rows[0]['candidate']).getroot();part=root.find('part');part[:]=[];offset=0;expected=[]
for row in rows:
    p=Path(row['candidate']);mm=ET.parse(p).findall('part/measure')
    for j,m in enumerate(mm,1):n=copy.deepcopy(m);n.set('number',str(offset+j));part.append(n)
    expected.extend({**e,'measure_index':offset+e['measure_index'],'measure_label':str(offset+e['measure_index'])}for e in analyze(p)[1]);offset+=len(mm)
candidate=OUT/'full-entrypoint-assembled.musicxml';ET.ElementTree(root).write(candidate,encoding='utf-8',xml_declaration=True);assert analyze(candidate)[1]==expected and candidate.read_bytes()==(OUT/'shared_and_volta-assembled.musicxml').read_bytes();result=compare(ROOT/'round34/unseen-new-work/evaluation-only-publisher.musicxml',candidate);assert result['strict']['matches']==1079 and result['strict']['observed']==1105 and result['native_whole_document']['matches']==1355 and result['native_whole_document']['observed']==1385
result.update(actual_complete_pdf_pages=4,all89_production_files_unchanged=True,actual_outputs_equal_independent_development_bytes=True,actual_all_original_pages_included=True,rows_provenance=rows,post_reference_development_not_unseen=True,general_goal_complete=False)
(OUT/'full-entrypoint-verification.json').write_text(json.dumps(result,indent=2));print(json.dumps({'strict':result['strict'],'native_per_bar':result['native_per_bar'],'whole_native':{k:v for k,v in result['native_whole_document'].items()if k not in ['missing','extra']},'all4_match':True},indent=2))
