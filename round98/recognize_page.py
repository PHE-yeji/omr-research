"""Local source-interval lyric recovery after original-image recognition."""
import argparse
import json
import subprocess
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

def export(case, candidate, geometry, rows, evidence, out):
    import importlib.util
    import types
    from interval_lyrics import prepare_rows, attach
    spec = importlib.util.spec_from_file_location('source_interval_renderer98',ROOT/'round90/recognize_page.py')
    renderer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(renderer)
    out = Path(out)
    out.mkdir(parents=True,exist_ok=False)
    data = prepare_rows(case,rows,evidence)
    prepared = out/'interval-rows.json'
    prepared.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    render = types.FunctionType(renderer.export.__code__,
        {**renderer.export.__globals__,'attach':attach},renderer.export.__name__,renderer.export.__defaults__)
    return render(case,candidate,geometry,prepared,out/'score')

def main():
    p = argparse.ArgumentParser(description=__doc__)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument('--image',type=Path)
    g.add_argument('--from-page-export',type=Path)
    p.add_argument('--out',type=Path,required=True)
    args = p.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True,exist_ok=False)
    previous = args.from_page_export
    if args.image:
        from fresh_stages import run
        previous = run(args.image.resolve(),out/'stages')
    from isolated_glyphs import collect,load
    old = load(previous/'audit.json')
    evidence = collect(old['case'],old['rows'],out/'isolated-glyphs')
    result = export(old['case'],old['candidate'],old['geometry_dir'],old['rows'],evidence,out/'export')
    print(json.dumps(dict(candidate=result['candidate'],new_lyrics=len(result['additions']),
        whole_score_accuracy_verified=False,full_lyric_accuracy_verified=False),ensure_ascii=False))

if __name__ == '__main__':
    main()
