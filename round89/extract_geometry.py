"""Independent local homr staff, head and system geometry for lyric roles."""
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
    original = out / ('original' + image.suffix)
    shutil.copyfile(image, original)
    import torch
    torch.set_num_threads(4)
    import onnxruntime as ort
    ort.preload_dlls()
    import homr.main as hm
    config = hm.ProcessingConfig(False, False, False, False, -1, True, True, False, False)
    single = hm.detect_single_staffs(str(original), config)
    symbols = hm.predict_symbols(single.debug, single.predictions)

    def staff_record(staff):
        return {'is_grandstaff': staff.is_grandstaff,
                'points': [{'source_lines': [list(map(float, single.to_input_image((p.x, y))))
                                            for y in p.y]} for p in staff.grid]}
    geometry = {'staffs': [staff_record(s) for s in single.staffs],
                'heads': [{'center': list(map(float, single.to_input_image(h.center))),
                           'size': list(map(float, h.size))} for h in symbols.noteheads]}
    groups = hm.group_staffs(single.predictions, single.staffs)
    systems = [{'index': i, 'parts': [staff_record(s) for s in group.staffs]} for i, group in enumerate(groups)]
    for name, data in [('segmentation.json', geometry), ('systems.json', systems)]:
        (out / name).write_text(json.dumps(data, indent=2), encoding='utf-8')
    sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
    assert sha(original) == sha(image)
    result = {'image': str(image), 'image_sha256': sha(image), 'original_copy': str(original),
              'segmentation_sha256': sha(out / 'segmentation.json'),
              'systems_sha256': sha(out / 'systems.json'), 'staffs': len(geometry['staffs']),
              'systems': len(systems), 'manual_transcription_used': False,
              'historical_geometry_or_candidates_used': False}
    (out / 'geometry-audit.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--image', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    extract(args.image, args.out)
