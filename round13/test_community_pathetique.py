"""Actual fork inference once, two generator variants on identical predictions.

No reference score is read. Uses the previously downloaded fork checkpoint396.
"""
import copy,hashlib,json,shutil,sys,time,traceback
from concurrent.futures import Future
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
FORK=ROOT.parent/'homr-community-tests/source-fschuh'
sys.path.insert(0,str(FORK))
import torch
torch.set_num_threads(4)
import onnxruntime as ort
ort.preload_dlls()
import homr.main as main
from homr.music_xml_generator import XmlGeneratorArguments
OUT=ROOT/'round13/community-pathetique'
OUT.mkdir(exist_ok=True)
assert not (OUT/'result.json').exists(),'Completed inference must not be repeated'
def future(value):
    f=Future();f.set_result(value);return f
main.detect_title=lambda *a,**k:future('')
main.read_tempo_marks_in_background=lambda *a,**k:future([])
original=main.generate_xml
def compare(args,voices,title,visual_sidecar=None):
    tokens=[[{k:getattr(s,k)for k in['rhythm','pitch','lift','articulation','slur','position']}for s in v]for v in voices]
    (OUT/'tokens.json').write_text(json.dumps(tokens,indent=2))
    plain=original(XmlGeneratorArguments(),copy.deepcopy(voices),title)
    plain.write(str(OUT/'default.musicxml'))
    repaired=original(args,voices,title,visual_sidecar=visual_sidecar)
    repaired.write(str(OUT/'repairs.musicxml'))
    return repaired
main.generate_xml=compare
source=ROOT/'round12/pathetique-independent-test/baseline/page-01/source.png'
target=OUT/'source.png';shutil.copy2(source,target)
status={'fork':'fschuh/homr','fork_source_directory':str(FORK),'checkpoint':396,
        'same_predictions_both_variants':True,'reference_used_by_inference':False,
        'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
        'title_tempo_ocr_disabled':True,'time_signature_ocr_unchanged':True}
start=time.perf_counter()
try:
    cfg=main.ProcessingConfig(False,False,False,False,-1,True,True,False,True)
    result=main.process_image(str(target),cfg,XmlGeneratorArguments(
        repair_shared_notehead_timing=True,read_time_signatures=True,repair_tuplets=True,
        guess_meter_per_section=True))
    status.update(exit_code=0,output=str(result.musicxml_path))
except Exception as e:
    traceback.print_exc();status.update(exit_code=1,error=repr(e))
finally:
    main.generate_xml=original
status['seconds']=round(time.perf_counter()-start,2)
(OUT/'result.json').write_text(json.dumps(status,indent=2));print(json.dumps(status),flush=True)
