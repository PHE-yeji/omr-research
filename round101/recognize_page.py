"""Run the current image chain, then resolve source-proved lyric/dynamic conflicts."""
import argparse
import importlib.util
import json
import subprocess
import sys
import types
from pathlib import Path

from source_text_dynamics import ROOT,prepare,sha,load

def export(previous,out):
    previous=Path(previous).resolve()
    old=load(previous/'audit.json')
    candidate=previous/'candidate.musicxml'
    assert sha(candidate)==old['candidate_sha256']
    root,audit=prepare(old['case'],candidate,old['rows'],old['combined_native_owners'])
    audit.update(combined_native_owners=old['combined_native_owners'],additions=[],
        source_export_audit=str(previous/'audit.json'),source_export_audit_sha256=sha(previous/'audit.json'))
    audit['inputs'].append(dict(path=str(previous/'audit.json'),sha256=sha(previous/'audit.json')))
    spec=importlib.util.spec_from_file_location('renderer101',ROOT/'round90/recognize_page.py')
    renderer=importlib.util.module_from_spec(spec);spec.loader.exec_module(renderer)
    def resolved(*args):return root,audit
    function=types.FunctionType(renderer.export.__code__,
        {**renderer.export.__globals__,'attach':resolved},renderer.export.__name__,renderer.export.__defaults__)
    return function(old['case'],candidate,old['geometry_dir'],old['rows'],out)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    group=parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--image',type=Path)
    group.add_argument('--from-page-export',type=Path)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args();out=args.out.resolve();out.mkdir(parents=True,exist_ok=False)
    previous=args.from_page_export
    if args.image:
        subprocess.run([sys.executable,'-X','utf8',str(ROOT/'round99/recognize_page.py'),
                        '--image',str(args.image.resolve()),'--out',str(out/'stage99')],check=True)
        previous=out/'stage99/export'
    result=export(previous,out/'export')
    print(json.dumps(dict(candidate=result['candidate'],removed_false_dynamics=len(result['removed_dynamics']),
        lyric_nodes=result['lyric_nodes'],whole_score_accuracy_verified=False),ensure_ascii=False))

if __name__=='__main__':main()
