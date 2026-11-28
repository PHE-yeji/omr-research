import copy,hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round37';sys.path[:0]=[str(ROOT/'round34'),str(ROOT/'round9')]
from evaluation_helpers import compare,analyze
from run_checks import schema
from lxml import etree
load=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();manifest=load(OUT/'entrypoint-final/manifest.json');frozen=load(OUT/'production-frozen.json');assert len(frozen)==85 and all(sha(r['path'])==r['sha256']for r in frozen);assert len(manifest['pages'])==4 and manifest['source_physical_staff_enabled'];rows=[]
for page,row in enumerate(manifest['pages'],1):
    p=Path(row['candidate']);schema().assertValid(etree.parse(str(p)));assert p.read_bytes()==(OUT/f'page-{page:02}-final-development.musicxml').read_bytes()
    rows.append({'page':page,'candidate':str(p),'sha256':sha(p),'matches_prototype_output_bytes':True,'changed_final_measures':row['source_physical_staff_measures']})
assert [r['page']for r in rows if r['changed_final_measures']]==[3,4]
root=ET.parse(rows[0]['candidate']).getroot();part=root.find('part');part[:]=[];offset=0;expected=[]
for row in rows:
    p=Path(row['candidate']);mm=ET.parse(p).findall('part/measure')
    for j,m in enumerate(mm,1):n=copy.deepcopy(m);n.set('number',str(offset+j));part.append(n)
    expected.extend({**e,'measure_index':offset+e['measure_index'],'measure_label':str(offset+e['measure_index'])}for e in analyze(p)[1]);offset+=len(mm)
candidate=OUT/'full-entrypoint-assembled.musicxml';ET.ElementTree(root).write(candidate,encoding='utf-8',xml_declaration=True);assert analyze(candidate)[1]==expected;assert candidate.read_bytes()==(OUT/'assembled-development.musicxml').read_bytes();r=compare(ROOT/'round34/unseen-new-work/evaluation-only-publisher.musicxml',candidate);assert r['strict']['matches']==1061 and r['native_per_bar']['matches']==1061
result={'full_actual_pdf_pages':4,'all85_production_files_unchanged':True,'actual4_outputs_equal_independent_development_bytes':True,'only_two_source_physical_staff_fields_changed':True,'strict':r['strict'],'independent_per_bar':r['native_per_bar'],'whole_native':{k:v for k,v in r['native_whole_document'].items()if k not in ['missing','extra']},'rows':rows,'general_goal_complete':False};(OUT/'full-entrypoint-verification.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
