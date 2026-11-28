import copy,hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_physical_role_clock import plan
from source_physical_role_export import apply
import cv2
OUT=ROOT/'round31/time-controls';OUT.mkdir(exist_ok=True);load=lambda p:json.loads(p.read_text());base=load(ROOT/'round31/physical-plan.json');RUN=ROOT/'round29/unseen-op55no2/first-inference';CASE=RUN/'baseline/page-05';FINAL=RUN/'page-05';candidate=ROOT/'round30/entrypoints/op55-on/page-05/source.candidate.musicxml';rows=[]
gray=cv2.imread(str(CASE/'source.png'),0)
for g in next(p for p in base['proposals']if p['measure']==3)['groups']:
    if g['digit']:
        x,y,w,h=g['digit']['box'];gray[y-2:y+h+2,x-2:x+w+2]=255
image=OUT/'source-without-all-source60-digits.png';cv2.imwrite(str(image),gray);p=plan(image,CASE/'source.musicxml',CASE/'tokens.json',load(FINAL/'augmented-segmentation.json'),load(FINAL/'beam-graph.json'),load(FINAL/'source-events.json')['octave_spans'],ROOT/'accidental-cnn/experiment3/model.pt');p['source_candidate_sha256']=hashlib.sha256(candidate.read_bytes()).hexdigest();out=OUT/'digits-erased.musicxml';a=apply(p,candidate,image,CASE/'tokens.json',out);assert 3 not in [r['measure']for r in a['changes']]and ET.parse(out).findall('part/measure')[2].find('attributes/time/senza-misura')is not None;rows.append({'name':'absent_printed_numbers_preserve_existing_free_marker','passed':True})
p=copy.deepcopy(base);root=ET.parse(CASE/'source.musicxml');time=root.find('part/measure/attributes/time');time[:]=[];ET.SubElement(time,'senza-misura');primary=OUT/'source-primary-without-numeric-meter.musicxml';root.write(primary,encoding='utf-8');p['primary']=str(primary)
for r in p['source_inputs']:
    if Path(r['path'])==CASE/'source.musicxml':r.update(path=str(primary),sha256=hashlib.sha256(primary.read_bytes()).hexdigest())
out=OUT/'numeric-context-withheld.musicxml';a=apply(p,candidate,CASE/'source.png',CASE/'tokens.json',out);assert not any(r['measure']in [3,4]for r in a['changes']);assert all(ET.parse(out).findall('part/measure')[mi-1].find('attributes/time/senza-misura')is not None for mi in [3,4]);rows.append({'name':'unproved_numeric_context_withholds_measured_restoration','passed':True,'withheld':a['withheld']});result={'passed':2,'total':2,'rows':rows};(OUT/'results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
