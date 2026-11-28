"""Complete multi-part homr first predictions; no piano-only postcorrection.

Every page is attempted. Failure is recorded, never converted into a pass.
"""
import argparse
import hashlib
import json
import shutil
import sys
import time
import traceback
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT.parent/'homr'), str(ROOT/'scripts'), str(ROOT/'round9'), str(ROOT.parent/'optimal-omr/scripts')]
sha = lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
load = lambda p:json.loads(Path(p).read_text(encoding='utf-8'))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    out = a.out.resolve()
    out.mkdir(exist_ok=False)
    frozen = load(ROOT/'round71/stack-final-frozen-v1.json')
    frozen += [{'path':str(Path(__file__).resolve()),'sha256':sha(__file__)}]
    assert all(sha(r['path'])==r['sha256'] for r in frozen)
    (out/'frozen-inputs.json').write_text(json.dumps(frozen, indent=2))
    import torch
    torch.set_num_threads(4)
    torch.manual_seed(20261111)
    import onnxruntime as ort
    ort.preload_dlls()
    import homr.main as hm
    import homr.staff_parsing as parsing
    from homr.music_xml_generator import XmlGeneratorArguments
    from run_checks import schema
    from lxml import etree
    from xml_events import analyze
    captured, geometry, systems = [], {}, []
    cleanup, detect, group = parsing._clean_up_voice, hm.detect_single_staffs, hm.group_staffs
    def capture(symbols):
        result = cleanup(symbols)
        captured.append([{**{k:getattr(s,k) for k in ['rhythm','pitch','lift','articulation','slur','position']},
                          'image_coordinates':list(map(float,s.image_coordinates)) if s.image_coordinates is not None else None}
                         for s in result])
        return result
    def staff_record(staff, mapper):
        return {'is_grandstaff':staff.is_grandstaff,
                'points':[{'source_lines':[list(map(float,mapper((p.x,y)))) for y in p.y]}
                          for p in staff.grid]}
    def capture_geometry(image_path, config):
        single = detect(image_path,config)
        symbols = hm.predict_symbols(single.debug,single.predictions)
        geometry.update(heads=[{'center':list(map(float,single.to_input_image(h.center))), 'size':list(map(float,h.size))}
                               for h in symbols.noteheads],
                        staffs=[staff_record(s,single.to_input_image) for s in single.staffs])
        geometry['_mapper'] = single.to_input_image
        return single
    def capture_groups(*args, **kwargs):
        result = group(*args, **kwargs)
        mapper = geometry['_mapper']
        systems.extend([{'index':i, 'parts':[staff_record(s,mapper) for s in row.staffs]}
                        for i,row in enumerate(result)])
        return result
    parsing._clean_up_voice, hm.detect_single_staffs, hm.group_staffs = capture,capture_geometry,capture_groups
    cfg = hm.ProcessingConfig(False,True,False,False,-1,True,True,False,False)
    rows = []
    validator = schema()
    for source in load(ROOT/'round83/page-inputs.json'):
        started = time.perf_counter()
        captured.clear();geometry.clear();systems.clear()
        folder = out/source['work']/f'page-{source["page"]:02}'
        folder.mkdir(parents=True)
        image = folder/'source.png'
        assert sha(source['image'])==source['sha256']
        shutil.copyfile(source['image'],image)
        row = {**source,'case':str(folder),'source_image_sha256':sha(image),
               'completed':False,'perfect_accuracy_verified':False}
        try:
            output = Path(hm.process_image(str(image),cfg,XmlGeneratorArguments()))
            row.update(completed=True,candidate=str(output),candidate_sha256=sha(output))
            tree = etree.parse(str(output))
            row['xsd_valid'] = validator.validate(tree)
            row['xsd_errors'] = [str(e) for e in validator.error_log]
            row['structure'], _ = analyze(output)
            root = ET.parse(output).getroot()
            row['lyrics_exported'] = len(root.findall('.//lyric'))
        except Exception:
            error = traceback.format_exc()
            (folder/'failure.txt').write_text(error, encoding='utf-8')
            row['failure'] = error
        finally:
            geometry.pop('_mapper',None)
            (folder/'tokens.json').write_text(json.dumps(captured,indent=2))
            (folder/'segmentation.json').write_text(json.dumps(geometry,indent=2))
            (folder/'systems.json').write_text(json.dumps(systems,indent=2))
            row.update(seconds=round(time.perf_counter()-started,2),
                       detected_staffs=len(geometry.get('staffs',[])),detected_systems=len(systems),
                       decoded_parts=len(captured))
            assert sha(image)==source['sha256']
            rows.append(row)
            (out/'progress.json').write_text(json.dumps({'attempted':len(rows),'expected':3,'pages':rows},indent=2))
            print(json.dumps({k:row[k] for k in ['work','page','completed','seconds','detected_staffs','detected_systems','decoded_parts']}),flush=True)
    assert all(sha(r['path'])==r['sha256'] for r in frozen)
    (out/'results.json').write_text(json.dumps({'attempted':len(rows),'expected':3,'all_frozen_inputs_unchanged':True,
                                              'pages':rows,'general_goal_complete':False},indent=2))


if __name__=='__main__':
    main()
