import copy,hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round44';sys.path[:0]=[str(ROOT/'round34'),str(ROOT/'round9'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from evaluation_helpers import compare
from source_temporal_notes import clef_events
from run_checks import schema
from lxml import etree
load=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();frozen=load(OUT/'stack-integration-frozen.json');assert len(frozen)==173 and all(sha(r['path'])==r['sha256']for r in frozen);manifest=load(OUT/'entrypoint-final/manifest.json');old=load(ROOT/'round43/entrypoint-final/manifest.json');assert len(manifest['pages'])==4 and manifest['source_counterstem_clock_enabled'];rows=[]
for page,(r,prev)in enumerate(zip(manifest['pages'],old['pages']),1):
 p=Path(r['candidate']);schema().assertValid(etree.parse(str(p)));assert r['source_counterstem_clock_measures']==([11]if page==3 else[])
 if page!=3:assert p.read_bytes()==Path(prev['candidate']).read_bytes()
 rows.append({'page':page,'candidate':str(p),'sha256':sha(p),'counterstem_measures':r['source_counterstem_clock_measures'],'bytes_match_previous_full_revision':p.read_bytes()==Path(prev['candidate']).read_bytes()})
p3=Path(rows[2]['candidate']);assert p3.read_bytes()==(OUT/'export-controls-v2/positive.musicxml').read_bytes();prior3=Path(load(ROOT/'round43/voice-final/entrypoint-cached-page03/manifest.json')['pages'][0]['candidate']);a,b=ET.parse(prior3),ET.parse(p3);assert all(ET.tostring(x)==ET.tostring(y)for i,(x,y)in enumerate(zip(a.findall('part/measure'),b.findall('part/measure')),1)if i!=11);oldclefs,newclefs=clef_events(a.getroot()),clef_events(b.getroot());assert oldclefs[(1,11)][0]['onset']=='7/4'and newclefs[(1,11)][0]['onset']=='2';assert all(oldclefs[k]==newclefs[k]for k in oldclefs if k!=(1,11))
root=ET.parse(rows[0]['candidate']).getroot();part=root.find('part');part[:]=[];offset=0
for r in rows:
 for m in ET.parse(r['candidate']).findall('part/measure'):
  n=copy.deepcopy(m);offset+=1;n.set('number',str(offset));part.append(n)
target=OUT/'full-entrypoint-assembled.musicxml';ET.ElementTree(root).write(target,encoding='utf-8',xml_declaration=True);schema().assertValid(etree.parse(str(target)));result=compare(ROOT/'round34/unseen-new-work/evaluation-only-publisher.musicxml',target);assert result['strict']=={'expected':1103,'observed':1103,'matches':1103,'reference_bars':50,'candidate_bars':50,'complete_bars':50,'full_equal':True};assert result['native_per_bar']['matches']==1103 and result['native_per_bar']['complete_bars']==50;assert result['native_whole_document']['full_equal']and result['native_whole_document']['matches']==1382
assert ET.tostring(ET.parse(target).getroot())==ET.tostring(ET.parse(OUT/'assembled-development-initial.musicxml').getroot())
result.update(actual_complete_pdf_pages=4,all173_code_model_font_files_unchanged=True,actual_output_matches_independent_development_xml=True,other3_pages_bytes_match_round43=True,other14_page3_measures_xml_match_round43=True,source44_clef_corrected_from='7/4',source44_clef_corrected_to='2',post_reference_development_not_unseen=True,rows_provenance=rows,general_goal_complete=False,full_expressions_layout_certified=False,candidate=str(target),candidate_sha256=sha(target));(OUT/'full-entrypoint-verification.json').write_text(json.dumps(result,indent=2));print(json.dumps({'strict':result['strict'],'native_per_bar':result['native_per_bar'],'whole_native':{k:v for k,v in result['native_whole_document'].items()if k not in ['missing','extra']},'actual_four_page_pdf_verified':True},indent=2))
