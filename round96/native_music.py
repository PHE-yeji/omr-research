"""Compose source-proved native whole seconds and filled chord decisions."""
import hashlib
import inspect
import json
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'round86'), str(ROOT / 'round82')]
import native_whole_seconds as whole
import source_native_chord_flags as flags
import source_group_geometry as group_shapes
whole_only = whole.write_case


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _physical_plan(module, case, segmentation, gray=None, token_override=None, **extra):
    case, segmentation = Path(case).resolve(), Path(segmentation).resolve()
    legacy_slot = (ROOT / 'round72/homr-first-v1' / case.parent.name / case.name / 'segmentation.json').resolve()
    permitted = {case / 'layout.json', case / 'source.reading.json'}

    def current_load(path):
        path = Path(path).resolve()
        if path == legacy_slot:
            return json.loads(segmentation.read_text(encoding='utf-8'))
        assert path in permitted, 'Unexpected historical source-data read: ' + str(path)
        return json.loads(path.read_text(encoding='utf-8'))

    def current_sha(path):
        return sha(segmentation if Path(path).resolve() == legacy_slot else path)

    private = types.FunctionType(module.plan.__code__,
        {**module.plan.__globals__, 'load': current_load, 'sha': current_sha},
        module.plan.__name__, module.plan.__defaults__)
    result = private(case, gray, token_override, **extra)
    for entry in result['inputs']:
        if Path(entry['path']).resolve() == legacy_slot:
            entry['path'] = str(segmentation)
    result['supplied_segmentation'] = str(segmentation)
    result['historical_geometry_or_candidate_used'] = False
    return result


def chord_plan(case, segmentation, gray=None, token_override=None):
    return _physical_plan(flags, case, segmentation, gray, token_override)


def new_body_plan(case, segmentation, required_symbols, gray=None):
    return _physical_plan(group_shapes, case, segmentation, gray, required_symbols=required_symbols)


def write_case(case, segmentation, gray=None):
    case = Path(case).resolve()
    plan = chord_plan(case, segmentation, gray)
    changes = [c for proposal in plan['proposals'] for c in proposal['changes']]

    def apply_chord_flags(reading):
        for change in changes:
            token = reading.tok[change['symbol']]
            assert token.get('chord', 0) == change['old_chord_score']
            token['chord'] = 1.0 if change['new_chord'] else 0.0

    # Preserve the owning exact raw replay assertion, then apply two
    # source-backed decisions before the original rhythm/clipping decoder.
    source = inspect.getsource(whole.write_case)
    anchor = 'proposals=plan(case,gray);allowed='
    assert source.count(anchor) == 1
    amended = source.replace(anchor, '_apply_source_chord_flags(rd)\n    ' + anchor)
    namespace = {**whole.write_case.__globals__, '_apply_source_chord_flags': apply_chord_flags}
    exec(compile(amended, '<combined-source-native-chord-decisions96>', 'exec'), namespace)
    result = namespace['write_case'](case, gray)
    result['chord_plan'] = plan
    result['chord_flag_changes'] = changes
    result['historical_geometry_or_candidate_used'] = False
    result['native_predicted_chord_scores_changed_on_disk'] = False
    result['binary_chord_decision_is_not_model_confidence'] = True
    assert all(sha(i['path']) == i['sha256'] for i in plan['inputs'])
    return result
