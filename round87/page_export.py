"""Reusable export stage for a locally inferred page and its source reading."""
import sys
from pathlib import Path
from xml.etree import ElementTree as E

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'round86'), str(ROOT / 'round84'), str(ROOT / 'round73')]
from native_whole_seconds import write_case
from copisteria_replay import reading
from source_staff_context import repair


def prepare(case):
    native = write_case(case)
    root, changes = repair(E.fromstring(native['candidate_xml']), reading(case))
    return root, native, changes
