"""Source-proved whole-note chord recovery with original-source identity."""
import argparse
import json
import subprocess
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))

def export(case,candidate,geometry,rows,out):
    import importlib.util
    import types
    from whole_export import prepare
    spec=importlib.util.spec_from_file_location('whole_renderer99',ROOT/'round90/recognize_page.py')
    renderer=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(renderer)
    def reconcile(case,candidate,segmentation,systems,rows):
        root,audit=prepare(case,candidate,segmentation)
        audit['additions']=[]
        return root,audit
    private=types.FunctionType(renderer.export.__code__,
        {**renderer.export.__globals__,'attach':reconcile},renderer.export.__name__,renderer.export.__defaults__)
    result=private(case,candidate,geometry,rows,out)
    assert not result['missing_imported_clef_definitions']
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument('--image',type=Path)
    g.add_argument('--from-page-export',type=Path)
    p.add_argument('--out',required=True,type=Path)
    args=p.parse_args()
    out=args.out.resolve();out.mkdir(parents=True,exist_ok=False)
    previous=args.from_page_export
    if args.image:
        stage=out/'stage98'
        subprocess.run([sys.executable,'-X','utf8',str(ROOT/'round98/recognize_page.py'),
                        '--image',str(args.image.resolve()),'--out',str(stage)],check=True)
        previous=stage/'export/score'
    a=load(previous/'audit.json')
    result=export(a['case'],a['candidate'],a['geometry_dir'],a['rows'],out/'export')
    print(json.dumps(dict(candidate=result['candidate'],new_source_notes=len(result['new_notes']),
        lyric_nodes=result['lyric_nodes'],whole_score_accuracy_verified=False,
        full_lyric_accuracy_verified=False),ensure_ascii=False))

if __name__=='__main__':main()
