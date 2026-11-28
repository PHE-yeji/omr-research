"""Reuse source-only diagnostic for a chosen measure; no expected pitches."""
import argparse
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
ap=argparse.ArgumentParser();ap.add_argument('--measure',type=int,default=10);args=ap.parse_args()
file=ROOT/'round22/probe_measure.py';source=file.read_text(encoding='utf-8').replace("n['measure']!=7",f"n['measure']!={args.measure}").replace('measure7-',f'measure{args.measure}-').replace("ROOT/'round22'","ROOT/'round24'")
exec(compile(source,str(file),'exec'),{'__file__':str(file)})
