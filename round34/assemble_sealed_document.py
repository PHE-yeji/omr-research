"""Concatenate every sealed page without changing musical events or time.

No reference file is consulted. Per-page generator contexts are carried intact.
This is an explicit document assembly artifact, not a replacement page result.
"""
import collections,copy,hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round34/unseen-new-work';sys.path[:0]=[str(ROOT.parent/'optimal-omr/scripts'),str(ROOT/'round9')]
from xml_events import analyze
from run_checks import schema
from lxml import etree
seal=json.loads((OUT/'all-pages-first-inference-seal.json').read_text());paths=[Path(r['candidate'])for r in seal['pages']];assert all(hashlib.sha256(p.read_bytes()).hexdigest()==r['candidate_sha256']for p,r in zip(paths,seal['pages']))
root=ET.parse(paths[0]).getroot();part=root.find('part');assert len(root.findall('part'))==1
for m in list(part):part.remove(m)
records=[];expected=[];offset=0
for page,path in enumerate(paths,1):
    page_root=ET.parse(path).getroot();assert len(page_root.findall('part'))==1;mm=page_root.findall('part/measure');_,events=analyze(path)
    for local,m in enumerate(mm,1):
        target=copy.deepcopy(m);target.set('number',str(offset+local));part.append(target)
    expected.extend({**n,'measure_index':offset+n['measure_index'],'measure_label':str(offset+n['measure_index'])}for n in events)
    records.append({'page':page,'local_bars':len(mm),'global_indices':[offset+1,offset+len(mm)],'source_candidate':str(path),'source_candidate_sha256':hashlib.sha256(path.read_bytes()).hexdigest()});offset+=len(mm)
output=OUT/'assembled-first-candidate.musicxml';assert not output.exists();ET.ElementTree(root).write(output,encoding='utf-8',xml_declaration=True);schema().assertValid(etree.parse(str(output)));assert analyze(output)[1]==expected
result={'assembled_utc_without_reference_read':True,'page_predictions_not_rewritten':True,'source_pages':4,'assembled_bars':offset,'all_note_rest_events_preserved_except_explicit_global_measure_labels':True,'schema_valid':True,'candidate':str(output),'candidate_sha256':hashlib.sha256(output.read_bytes()).hexdigest(),'page_map':records}
(OUT/'document-assembly.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
