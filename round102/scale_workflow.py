"""Explicit alternate-resolution experiment; no automatic candidate selection."""
import math
from pathlib import Path

def trial_size(native,factor):
    if not math.isfinite(factor) or not 1<factor<=2:
        raise ValueError('Experimental detector factor must be finite and in (1,2]')
    return min(4096,max(640,round(native*factor/32)*32))

def stage_commands(image,out,factor):
    trial_size(2080,factor)
    out=Path(out)
    steps=[('native',['--image',str(image),'--out',str(out/'native-first-prediction')]),
           ('alternate',['--native-case',str(out/'native-first-prediction'),'--factor',str(factor),
                         '--out',str(out/'alternate-first-prediction')]),
           ('geometry',['--image',str(out/'alternate-first-prediction/source.png'),
                        '--out',str(out/'independent-geometry')])]
    previous=None
    for version in [89,90,93,94,95,96,97,98,99,101]:
        inputs=['--case',str(out/'alternate-first-prediction'),'--geometry-dir',str(out/'independent-geometry')] if previous is None else ['--from-page-export',str(previous)]
        steps.append((version,[*inputs,'--out',str(out/f'stage{version}')]))
        previous=out/f'stage{version}'/('export/score' if version==98 else 'export')
    return steps
