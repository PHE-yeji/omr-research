"""Run the unchanged source pipeline with an additional accidental owner veto."""
import hashlib
import json
import runpy
import sys
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'round71'), str(ROOT/'experimental'), str(ROOT/'rhythm'), str(ROOT/'scripts')]
import source_accidentals
from source_accidental_owner import filter_plan

legacy = source_accidentals.plan


def plan(image, primary, tokens, segmentation, glyph_model, exclude_measures=()):
    original = legacy(image, primary, tokens, segmentation, glyph_model, exclude_measures)
    filtered, _ = filter_plan(cv2.imread(str(image), 0), segmentation,
                              json.loads(Path(tokens).read_text()), original)
    return filtered


if __name__ == '__main__':
    source_accidentals.plan = plan
    runpy.run_path(str(ROOT/'round68/run_free_cadenza_lazy.py'), run_name='__main__')
