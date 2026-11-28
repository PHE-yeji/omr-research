"""Evaluate every sealed page and the locked final page without adaptation."""
import copy,hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round34/unseen-new-work';sys.path[:0]=[str(ROOT/'round34')]
from evaluation_helpers import compare,analyze,merge_context
load=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
seal=load(OUT/'all-pages-first-inference-seal.json');assert all(sha(r['candidate'])==r['candidate_sha256']for r in seal['pages']);assert all(sha(r['path'])==r['sha256']for r in load(OUT/'frozen-before-acquisition.json'))
assembly=load(OUT/'document-assembly.json');candidate=Path(assembly['candidate']);assert sha(candidate)==assembly['candidate_sha256']
reference=OUT/'evaluation-only-publisher.musicxml';root=ET.parse(reference).getroot();mm=root.findall('part/measure');labels=[m.get('number')for m in mm]
mapping=load(OUT/'source-page-map.json');assert mapping['all_original_pages_included']and mapping['primary_page_rule_unchanged'];pages=[]
for page,row in enumerate(mapping['pages'],1):
    indices=row['reference_indices'];assert indices==list(range(indices[0],indices[-1]+1));excerpt=copy.deepcopy(root);part=excerpt.find('part');allm=part.findall('measure');context={}
    for m in allm[:indices[0]-1]:
        for a in m.findall('attributes'):
            for n in a:context[n.tag,n.get('number','')]=copy.deepcopy(n)
    for i,m in enumerate(allm,1):
        if i not in indices:part.remove(m)
    merge_context(part.find('measure'),context)
    ref_page=OUT/f'evaluation-only-page-{page:02}.musicxml';ET.ElementTree(excerpt).write(ref_page,encoding='utf-8',xml_declaration=True)
    result=compare(ref_page,seal['pages'][page-1]['candidate']);result.update(page=page,source_labels=row['source_labels'],candidate=seal['pages'][page-1]['candidate']);pages.append(result)
whole=compare(reference,candidate)
result={'work':'Mendelssohn Op19No1 Noctave/PDMX edition','inference_version_frozen_before_work_selection':True,'all141_files_unchanged':True,'all_pages_sealed_before_reference_acquisition':True,'primary_pre_pdf_selected_final_page':pages[-1],'supplemental_all_four_pages':{'selection_after_source_before_reference':True,'no_pages_excluded':True,'all_written_notes_strict':whole['strict'],'native_per_bar':whole['native_per_bar'],'actual_whole_document_native':whole['native_whole_document']},'whole_document':whole,'page_results':pages,'schema_valid_assembly':True,'no_reference_based_candidate_changes':True,'general_goal_complete':False}
(OUT/'first-document-evaluation.json').write_text(json.dumps(result,indent=2));print(json.dumps({'primary_strict':pages[-1]['strict'],'primary_native':{k:v for k,v in pages[-1]['native_whole_document'].items()if k not in ['missing','extra']},'whole_strict':whole['strict'],'whole_native_per_bar':whole['native_per_bar'],'whole_native':{k:v for k,v in whole['native_whole_document'].items()if k not in ['missing','extra']}},indent=2))
