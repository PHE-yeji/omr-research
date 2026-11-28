"""Create a source-proved tie revision; preserve the original prediction separately."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import shutil
from xml.etree import ElementTree as E

from owning_context import capture, reading, write
from tie_context import classify, revise_tokens
from tree_contract import require_only_curve_delta

load = lambda p: json.loads(Path(p).read_text(encoding='utf8'))
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def revise(case, geometry, out):
    case, geometry, out = [Path(p).resolve() for p in [case, geometry, out]]
    if out.exists():
        raise ValueError('Use a fresh directory to preserve raw predictions and failed revisions')
    source_sha = sha(case / 'source.png')
    audit_path = geometry / 'geometry-audit.json'
    if audit_path.exists():
        ga = load(audit_path)
        if ga.get('image_sha256') != source_sha:
            raise ValueError('Independent geometry source hash does not match')
        if ga.get('segmentation_sha256') and ga['segmentation_sha256'] != sha(geometry / 'segmentation.json'):
            raise ValueError('Independent notehead geometry changed since extraction')
    elif not (geometry / 'source.png').is_file() or sha(geometry / 'source.png') != source_sha:
        raise ValueError('Historical geometry must retain its identical original source image')
    context = capture(case)
    from PIL import Image
    import numpy as np
    with Image.open(case / 'source.png') as image:
        pixels = np.asarray(image.convert('L'))
    layout = load(case / 'layout.json'); original = load(case / 'source.reading.json')
    proposed = classify(layout, original['tokens'], context['kept_tie_pairs'], context['events'],
                        load(geometry / 'segmentation.json')['heads'], pixels)
    tokens, changes = revise_tokens(original['tokens'], proposed)
    restored = copy.deepcopy(tokens)
    for change in changes:
        restored[str(change['start'])]['tie'] = change['old_tie']
    assert restored == original['tokens'], 'Unrelated original token field changed'
    out.mkdir(parents=True)
    for name in ['source.png', 'original.png', 'layout.json', 'source.reading.json', 'source.musicxml']:
        if (case / name).is_file(): shutil.copy2(case / name, out / name)
    if changes:
        (out / 'source.reading.json').write_text(json.dumps({**original, 'tokens': tokens}), encoding='utf8')
        xml = write.write(reading(out))
        require_only_curve_delta((case / 'source.musicxml').read_bytes(), xml)
        (out / 'source.musicxml').write_text(xml, encoding='utf8')
    assert sha(out / 'source.png') == source_sha and (out / 'layout.json').read_bytes() == (case / 'layout.json').read_bytes()
    assert E.tostring(E.fromstring(write.write(reading(out)))) == E.tostring(E.parse(out / 'source.musicxml').getroot())
    inputs = [case / name for name in ['source.png', 'layout.json', 'source.reading.json', 'source.musicxml']]
    inputs.append(geometry / 'segmentation.json')
    inputs.append(audit_path if audit_path.exists() else geometry / 'source.png')
    result = dict(changes=changes, base_case=str(case), geometry_dir=str(geometry),
                  source_sha256=source_sha, case=str(out), candidate=str(out / 'source.musicxml'),
                  inputs=[dict(path=str(p), sha256=sha(p)) for p in inputs],
                  layout_symbols_and_source_pixels_exact=True, token_delta_only_proved_tie_flags=True,
                  owning_tree_exact=True, original_prediction_preserved=True,
                  manual_reference_used=False, experimental=True, whole_score_accuracy_verified=False)
    (out / 'tie-revision-audit.json').write_text(json.dumps(result, indent=2), encoding='utf8')
    return result


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--case', required=True, type=Path)
    p.add_argument('--geometry-dir', required=True, type=Path)
    p.add_argument('--out', required=True, type=Path)
    a = p.parse_args(); result = revise(a.case, a.geometry_dir, a.out)
    print(json.dumps(dict(candidate=result['candidate'], revised_ties=len(result['changes']), experimental=True)))
