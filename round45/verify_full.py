import collections,copy,hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round45';sys.path[:0]=[str(ROOT/'round34'),str(ROOT/'round9'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from evaluation_helpers import compare
from source_actual_rests import events as rests
from source_temporal_notes import read as notes
from run_checks import schema
from lxml import etree
load=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();frozen=load(OUT/'stack-integration-frozen.json');assert all(sha(r['path'])==r['sha256']for r in frozen);manifest=load(OUT/'entrypoint-final/manifest.json');old=load(ROOT/'round44/entrypoint-final/manifest.json');assert len(manifest['pages'])==4 and manifest['source_rest_clocks_enabled'];provenance=[];root=None;part=None;offset=0
for page,(r,prev)in enumerate(zip(manifest['pages'],old['pages']),1):
    path=Path(r['candidate']);schema().assertValid(etree.parse(str(path)));assert r['source_rest_clock_measures']==({1:[14],2:[4]}.get(page,[]))
    if page in [1,2]:assert path.read_bytes()==(OUT/f'page{page}-development-final.musicxml').read_bytes()
    else:assert path.read_bytes()==Path(prev['candidate']).read_bytes()
    fields=['measure','staff','onset','duration','step','alter','octave','grace','chord'];signature=lambda p:collections.Counter(tuple(n[k]for k in fields)for n in notes(ET.parse(p).getroot()));assert signature(path)==signature(prev['candidate'])
    provenance.append({'page':page,'candidate':str(path),'sha256':sha(path),'rest_measures':r['source_rest_clock_measures'],'matches_independent_development_or_unchanged_previous_page':True,'all_pitched_fields_preserved':True})
    if root is None:root=ET.parse(path).getroot();part=root.find('part');part[:]=[]
    for m in ET.parse(path).findall('part/measure'):
        n=copy.deepcopy(m);offset+=1;n.set('number',str(offset));part.append(n)
target=OUT/'full-entrypoint-assembled.musicxml';ET.ElementTree(root).write(target,encoding='utf-8',xml_declaration=True);schema().assertValid(etree.parse(str(target)));reference=ROOT/'round34/unseen-new-work/evaluation-only-publisher.musicxml';result=compare(reference,target);assert result['strict']['full_equal']and result['strict']['matches']==1103 and result['native_per_bar']['matches']==1103 and result['native_whole_document']['full_equal']and result['native_whole_document']['matches']==1382
def visible(path):
    result=collections.Counter()
    for mi,rr in rests(ET.parse(path).getroot()).items():
        for r in rr:
            if r['node'].get('print-object')=='no':continue
            kind=r['type']
            if r['onset']=='0'and r['duration']=='4'and(kind=='whole'or r['node'].find('rest').get('measure')=='yes'):kind='full-measure-4'
            result[(mi,r['staff'],r['onset'],r['duration'],kind,r['dots'],r['grace'])]+=1
    return result
a,b=visible(reference),visible(target);assert a==b and sum(b.values())==28
seal=load(ROOT/'round34/unseen-new-work/all-pages-first-inference-seal.json');assert all(sha(r['candidate'])==r['candidate_sha256']for r in seal['pages'])
rr=rests(root);assert not rr[14]and any(r['staff']=='2'and r['onset']=='0'and r['duration']=='1'for r in rr[22]);assert len(rr[42])==2
result.update(visible_rest_fields={'expected':28,'observed':28,'matches':28,'full_equal':True,'hidden_reference_rests_excluded':9,'whole_measure_equal_time_spelling_canonicalized':True,'voice_identity_not_certified':True},actual_original_pdf_pages_reinferred=4,frozen_entries=len(frozen),all_code_model_font_hashes_unchanged=True,first4_sealed_predictions_unchanged=True,source22_mapping_correction='page2 local4 after 18 page1 bars; old round44 local6 screenshot was source24',source42_two_real_rests_preserved=True,post_reference_development_not_new_unseen_success=True,full_expressions_layout_certified=False,general_goal_complete=False,candidate=str(target),candidate_sha256=sha(target),pages=provenance)
assert target.read_bytes()==(OUT/'assembled-development.musicxml').read_bytes();(OUT/'full-entrypoint-verification.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:result[k]for k in ['strict','native_whole_document','visible_rest_fields','actual_original_pdf_pages_reinferred']},indent=2))
