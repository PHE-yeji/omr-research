"""Compose physical whole-chord decisions with existing native source rules."""
import importlib.util
import types
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('native_source96_for99',ROOT/'round96/native_music.py')
previous=importlib.util.module_from_spec(spec)
spec.loader.exec_module(previous)
from source_whole_flags import plan

sha=previous.sha
new_body_plan=previous.new_body_plan
whole_only=previous.whole_only

def write_case(case,segmentation,gray=None):
    whole_plan=plan(case,segmentation,gray)
    proposals=whole_plan['proposals']

    def chord_plan(case,segmentation,gray=None):
        result=previous.chord_plan(case,segmentation,gray)
        return {**result,'proposals':result['proposals']+proposals,
                'inputs':result['inputs']+whole_plan['inputs']}

    def attachment_plan(case,gray=None):
        return previous.whole.plan(case,gray)+proposals

    whole_fn=types.FunctionType(previous.whole.write_case.__code__,
        {**previous.whole.write_case.__globals__,'plan':attachment_plan},
        previous.whole.write_case.__name__,previous.whole.write_case.__defaults__)
    proxy=types.SimpleNamespace(**vars(previous.whole))
    proxy.write_case=whole_fn
    combined=types.FunctionType(previous.write_case.__code__,
        {**previous.write_case.__globals__,'chord_plan':chord_plan,'whole':proxy},
        previous.write_case.__name__,previous.write_case.__defaults__)
    result=combined(case,segmentation,gray)
    result['whole_source_plan']=whole_plan
    return result
