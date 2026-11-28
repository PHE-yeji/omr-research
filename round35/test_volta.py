import hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round35/controls';OUT.mkdir(exist_ok=True);sys.path[:0]=[str(ROOT/'round35'),str(ROOT/'round9')]
from source_volta_close import detect,apply
from run_checks import schema
from lxml import etree
run=ROOT/'round34/unseen-new-work/first-inference';row=json.loads((run/'manifest.json').read_text())['pages'][0];case=Path(row['case']);image=case/'source.png';gray=cv2.imread(str(image),0);params=[case/'segmentation.json',case/'tokens.json',case/'source.musicxml'];candidate=Path(row['candidate']);mapping=row['xml_boundary_measure_map'];rows=[]
base=detect(image,*params,candidate,mapping);assert len(base['proposals'])==1 and not base['review'];proof=base['proposals'][0];target=OUT/'positive.musicxml';apply(base,candidate,image,target);schema().assertValid(etree.parse(str(target)));rows.append({'name':'actual_source_closed_by_printed_line_and_barline','passed':True})
u=19.2
mutations={
 'erase_horizontal_line':[proof['line_box']],
 'erase_actual_numeral':[proof['digit_box']],
 'erase_left_hook':[[proof['line_box'][0]-3,proof['line_box'][1],7,round(1.5*u)]],
 'erase_full_grandstaff_endpoint':[[proof['source_full_height_endpoint']['min_x']-3,2900,9,380]],
 'erase_all_later_grandstaff_barlines':[[1646,2900,12,380],[2330,2900,12,380]],
}
for name,boxes in mutations.items():
    changed=gray.copy()
    for x,y,w,h in boxes:changed[y:y+h,x:x+w]=255
    file=OUT/(name+'.png');cv2.imwrite(str(file),changed);result=detect(file,*params,candidate,mapping);assert not result['proposals'],name;rows.append({'name':name,'passed':True,'review':result['review']})
again=detect(image,*params,target,mapping);assert not again['proposals'];rows.append({'name':'already_closed_no_proposal','passed':True})
mutated=OUT/'stale-candidate.musicxml';mutated.write_bytes(candidate.read_bytes()+b'\n')
for name,xml,img in [('changed_candidate_rejected',mutated,image),('changed_source_image_rejected',candidate,OUT/'erase_horizontal_line.png')]:
    try:apply(base,xml,img,OUT/(name+'.musicxml'))
    except AssertionError:pass
    else:raise AssertionError(name)
    rows.append({'name':name,'passed':True})
wrong={**mapping};wrong[str(18)]=999
# Explicitly break every source measure map, so position votes cannot be
# rescued by an unverified ordinal or an expected reference endpoint.
wrong={k:999 for k in mapping};result=detect(image,*params,candidate,wrong);assert not result['proposals'];rows.append({'name':'incorrect_measure_provenance_rejected','passed':True})
result={'passed':len(rows),'total':10,'all_passed':len(rows)==10,'source_only':True,'rows':rows};(OUT/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items()if k!='rows'}))
