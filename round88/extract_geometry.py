"""Run local homr segmentation for independent source staff/head geometry."""
import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / 'homr'))


def extract(image, out):
    image, out = Path(image).resolve(), Path(out).resolve()
    out.mkdir(parents=True, exist_ok=False)
    source = out / ('original' + image.suffix)
    shutil.copyfile(image, source)
    import torch
    torch.set_num_threads(4)
    import onnxruntime as ort
    ort.preload_dlls()
    import homr.main as hm
    config = hm.ProcessingConfig(False, False, False, False, -1, True, True, False, False)
    single = hm.detect_single_staffs(str(source), config)
    symbols = hm.predict_symbols(single.debug, single.predictions)
    geometry = {
        'heads': [{'center': list(map(float, single.to_input_image(h.center))),
                   'size': list(map(float, h.size))} for h in symbols.noteheads],
        'staffs': [{'is_grandstaff': staff.is_grandstaff,
                    'points': [{'source_lines': [list(map(float, single.to_input_image((p.x, y))))
                                                 for y in p.y]} for p in staff.grid]}
                   for staff in single.staffs]}
    output = out / 'segmentation.json'
    output.write_text(json.dumps(geometry, indent=2), encoding='utf-8')
    sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
    assert sha(source) == sha(image)
    audit = {'image': str(image), 'image_sha256': sha(image), 'original_copy': str(source),
             'segmentation': str(output), 'segmentation_sha256': sha(output),
             'staffs': len(geometry['staffs']), 'heads': len(geometry['heads']),
             'engine': 'local homr staff and notehead segmentation',
             'historical_segmentation_or_candidate_used': False,
             'manual_transcription_used': False}
    (out / 'geometry-audit.json').write_text(json.dumps(audit, indent=2), encoding='utf-8')
    print(json.dumps(audit, indent=2))
    return output


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--image', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    extract(args.image, args.out)
