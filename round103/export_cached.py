"""Explicit same-source evidence replay for experiments; not a fresh-image claim."""
import argparse
from pathlib import Path
from recognize_page import export_stages

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--case', type=Path, required=True)
    p.add_argument('--geometry-dir', type=Path, required=True)
    p.add_argument('--rows', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    print(export_stages(a.case, a.geometry_dir, a.out, a.rows))
