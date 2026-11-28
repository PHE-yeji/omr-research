"""Create a new owning reading from native tokens plus source-supported missing heads."""
import argparse
import json
from pathlib import Path
import shutil
import sys
from xml.etree import ElementTree as E

from missing_heads import recover, verify_sources

ROOT = Path(__file__).resolve().parents[1]
load = lambda p: json.loads(Path(p).read_text(encoding='utf8'))


def build(native, alternate, geometry, out):
    native, alternate, geometry, out = [Path(p).resolve() for p in [native, alternate, geometry, out]]
    if out.exists():
        raise ValueError('Use a new output directory; keep first predictions')
    source_sha = verify_sources(native / 'source.png', alternate / 'source.png',
                                load(geometry / 'geometry-audit.json'))
    from PIL import Image
    with Image.open(native / 'source.png') as image:
        gray = image.convert('L')
        # PixelAccess is indexed [x,y], whereas recover accepts row-major pixels.
        import numpy as np
        pixels = np.asarray(gray)
    original_layout = load(native / 'layout.json')
    original_reading = load(native / 'source.reading.json')
    alternate_layout = load(alternate / 'layout.json')
    alternate_reading = load(alternate / 'source.reading.json')
    layout, tokens, audit = recover(original_layout, original_reading['tokens'], alternate_layout,
                                    alternate_reading['tokens'], load(geometry / 'segmentation.json')['heads'], pixels)
    sys.path.insert(0, str(ROOT / 'round73'))
    from copisteria_replay import reading
    from copisteria import write
    native_root = E.parse(native / 'source.musicxml').getroot()
    if E.tostring(E.fromstring(write.write(reading(native)))) != E.tostring(native_root):
        raise ValueError('Native reading does not replay its owning XML')
    out.mkdir(parents=True)
    for name in ['source.png', 'layout.json', 'source.reading.json', 'source.musicxml']:
        shutil.copy2(native / name, out / name)
    shutil.copy2(native / 'source.png', out / 'original.png')
    for cache in native.glob('source.dets_*.json'):
        shutil.copy2(cache, out / cache.name)
    if audit['added']:
        (out / 'layout.json').write_text(json.dumps(layout), encoding='utf8')
        (out / 'source.reading.json').write_text(json.dumps({**original_reading, 'tokens': tokens}), encoding='utf8')
        (out / 'source.musicxml').write_text(write.write(reading(out)), encoding='utf8')
    assert layout['syms'][:len(original_layout['syms'])] == original_layout['syms']
    assert all(tokens[k] == v for k, v in original_reading['tokens'].items())
    audit.update(native_case=str(native), alternate_case=str(alternate), geometry_dir=str(geometry),
                 source_sha256=source_sha, native_prediction_retained=True, manual_reference_used=False,
                 owning_reading_replay=True, experimental=True, candidate=str(out / 'source.musicxml'))
    (out / 'recovery-audit.json').write_text(json.dumps(audit, indent=2), encoding='utf8')
    return audit


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--native-case', type=Path, required=True)
    p.add_argument('--alternate-case', type=Path, required=True)
    p.add_argument('--geometry-dir', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    result = build(a.native_case, a.alternate_case, a.geometry_dir, a.out)
    print(json.dumps(dict(candidate=result['candidate'], added=len(result['added']), experimental=True)))
