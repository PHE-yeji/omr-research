import collections,copy,json,sys,hashlib,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round43/voice-final';sys.path[:0]=[str(ROOT/'round34'),str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT/'round9')]
from evaluation_helpers import compare
from source_temporal_notes import clef_events
from xml_events import analyze
from run_checks import schema
from lxml import etree
load=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();frozen=load(OUT/'production-frozen.json');assert all(sha(r['path'])==r['sha256']for r in frozen)
previous=load(ROOT/'round43/entrypoint-final/manifest.json');cached=load(OUT/'entrypoint-cached-page03/manifest.json');p3=Path(cached['pages'][0]['candidate']);assert p3.read_bytes()==(ROOT/'round43/serialization-probe/page03-development.musicxml').read_bytes();paths=[Path(r['candidate'])for r in previous['pages']];paths[2]=p3
old3=Path(previous['pages'][2]['candidate']);count=lambda p:collections.Counter(tuple(sorted(e.items()))for e in analyze(p)[1]);assert count(old3)==count(p3)
a,b=ET.parse(old3),ET.parse(p3);aa,bb=a.findall('part/measure'),b.findall('part/measure');assert all(ET.tostring(x)==ET.tostring(y)for i,(x,y)in enumerate(zip(aa,bb),1)if i!=9);assert clef_events(a.getroot())==clef_events(b.getroot())
root=ET.parse(paths[0]).getroot();part=root.find('part');part[:]=[];offset=0
for p in paths:
 schema().assertValid(etree.parse(str(p)))
 for m in ET.parse(p).findall('part/measure'):
  n=copy.deepcopy(m);offset+=1;n.set('number',str(offset));part.append(n)
target=OUT/'assembled.musicxml';ET.ElementTree(root).write(target,encoding='utf-8',xml_declaration=True);schema().assertValid(etree.parse(str(target)));result=compare(ROOT/'round34/unseen-new-work/evaluation-only-publisher.musicxml',target)
assert result['strict']['matches']==1095 and result['strict']['complete_bars']==49 and result['native_whole_document']['matches']==1371
result.update(candidate=str(target),candidate_sha256=sha(target),source42_note_fields_equal_round42=True,source42_clef_times_unchanged=True,other14_page3_measures_xml_unchanged=True,final_entrypoint_scope='cached original page03 with original image, tokens, masks; no fresh model inference in voice-final',prior_revision_actual_full_pdf_pages=4,production_files_frozen=len(frozen),post_reference_development_not_unseen=True,general_goal_complete=False,remaining_source44=True)
(OUT/'verification.json').write_text(json.dumps(result,indent=2));print(json.dumps({'strict':result['strict'],'whole':{k:v for k,v in result['native_whole_document'].items()if k not in ['missing','extra']},'actual_cached_entrypoint_equal_prototype':True},indent=2))
