import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round57'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT/'round9')]
from source_grace_chord_clock import plan
from source_grace_chord_export import apply
from run_checks import schema
from lxml import etree
m=json.loads((ROOT/'round56/actual-complete-schumann/manifest.json').read_text());results=[]
for row in m['pages']:
    page=row['page'];case=Path(row['case']);stage=Path(row['candidate_before_complete_lane']).parent;candidate=Path(row['candidate_before_document_context']);p=plan(case/'source.png',case/'source.musicxml',case/'tokens.json',stage/'augmented-segmentation.json',stage/'beam-graph.json',candidate);(ROOT/f'round57/pipeline-page{page}-plan.json').write_text(json.dumps(p,indent=2));target=ROOT/f'round57/pipeline-page{page}.musicxml';assert not target.exists();audit=apply(p,candidate,target);schema().assertValid(etree.parse(str(target)));expected=ROOT/f'round57/page{page}-development-v2.musicxml';equal=ET.tostring(ET.parse(target).getroot())==ET.tostring(ET.parse(expected).getroot());assert equal
    record={'page':page,'changes':audit['changes'],'equal_independent_pre_body_clock_development':equal};results.append(record);print(json.dumps(record),flush=True)
(ROOT/'round57/pipeline-stage-verification.json').write_text(json.dumps({'all_passed':True,'pages':results},indent=2))
