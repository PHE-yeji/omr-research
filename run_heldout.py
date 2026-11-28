"""Run an untuned octave-repair round on independent real-score pages."""
import hashlib,json,sys,time,traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parent
RESEARCH=ROOT.parent
sys.path[:0]=[str(RESEARCH/'homr'),str(ROOT/'scripts')]
import torch
torch.set_num_threads(4);torch.manual_seed(20261111)
import onnxruntime as ort
ort.preload_dlls()
import homr.main as main
import homr.staff_parsing as parsing
from homr.music_xml_generator import XmlGeneratorArguments
from repair_octave import repair
from lxml import etree

frozen=json.loads((ROOT/'round1-frozen.json').read_text())
def verify():
    for e in frozen:
        assert hashlib.sha256(Path(e['path']).read_bytes()).hexdigest()==e['sha256'],e['path']
verify()
captured=[];geometry=None
cleanup=parsing._clean_up_voice
def capture(symbols):
    result=cleanup(symbols)
    captured.append([{**{k:getattr(s,k) for k in ['rhythm','pitch','lift','articulation','slur','position']},
                      'image_coordinates':list(map(float,s.image_coordinates)) if s.image_coordinates is not None else None}
                     for s in result])
    return result
parsing._clean_up_voice=capture
single_detect=main.detect_single_staffs
def capture_geometry(image_path,config):
    global geometry
    single=single_detect(image_path,config)
    symbols=main.predict_symbols(single.debug,single.predictions)
    geometry={'heads':[{'center':list(map(float,single.to_input_image(h.center))),
                        'size':list(map(float,h.size))} for h in symbols.noteheads],
              'staffs':[{'points':[{'source_lines':[list(map(float,single.to_input_image((p.x,y)))) for y in p.y]}
                                  for p in staff.grid]} for staff in single.staffs]}
    return single
main.detect_single_staffs=capture_geometry
cfg=main.ProcessingConfig(False,False,False,False,-1,True,True,False,False)
schema_root=RESEARCH/'optimal-omr/models/musicxml-schema'
class Resolver(etree.Resolver):
    def resolve(self,url,pubid,context):
        local=schema_root/Path(url).name
        if local.exists():return self.resolve_filename(str(local),context)
parser=etree.XMLParser(no_network=True);parser.resolvers.add(Resolver())
schema=etree.XMLSchema(etree.parse(str(schema_root/'musicxml.xsd'),parser))
rows=[]
for case in json.loads((ROOT/'heldout-plan.json').read_text()):
    out=Path(case['directory']);status=out/'result.json'
    if status.exists():
        rows.append(json.loads(status.read_text()));continue
    start=time.perf_counter();captured.clear();geometry=None
    row={**case,'frozen_code_verified':True}
    try:
        image=out/'source.png'
        row['input_sha256']=hashlib.sha256(image.read_bytes()).hexdigest()
        main.process_image(str(image),cfg,XmlGeneratorArguments())
        (out/'tokens.json').write_text(json.dumps(captured,indent=2))
        (out/'segmentation.json').write_text(json.dumps(geometry,indent=2))
        audit=repair(image,out/'source.musicxml',out/'tokens.json',geometry,out/'candidate.musicxml')
        row.update(spans=len(audit['spans']),confirmed_spans=sum(s['confirmed'] for s in audit['spans']),
                   modified_notes=audit['modified_notes'],
                   unresolved_notes=sum(d['reason'] not in ['explicit_octave_span_and_matching_written_notehead','already_at_sounding_octave'] for d in audit['decisions']),
                   alignment_rejections=len(audit['alignment_rejections']),
                   onsets_durations_and_note_count_preserved=audit['onsets_durations_and_note_count_preserved'])
        schema.assertValid(etree.parse(str(out/'candidate.musicxml')))
        row.update(xsd_valid=True,completed=True)
    except Exception as exc:
        traceback.print_exc();row.update(completed=False,error=f'{type(exc).__name__}: {exc}')
    verify();row['seconds']=round(time.perf_counter()-start,2)
    status.write_text(json.dumps(row,indent=2));rows.append(row)
    (ROOT/'heldout-results.json').write_text(json.dumps(rows,indent=2))
    print('CASE_RESULT '+json.dumps(row),flush=True)
print('ALL_COMPLETED '+str(len(rows)),flush=True)
