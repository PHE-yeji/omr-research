"""Append source-proved chord-triplet timing to an immutable complete page export."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import types
from xml.etree import ElementTree as E

import cv2

from chord_plan import plan
from timeline import rewrite
from existing_readings import corroborate

ROOT=Path(__file__).resolve().parents[1]
_paths=sys.path[:]
try:
    sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts')]
    from beam_graph import detect
    from source_subbeams import discover
finally:sys.path[:]=_paths

load=lambda p:json.loads(Path(p).read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def load_fixed_views(case,digest):
    case=Path(case);inputs=[];seen=set()
    for _ in range(4):
        if case in seen:raise ValueError('Cyclic source-case provenance')
        seen.add(case);fusion=case/'fusion-audit.json'
        if fusion.exists():
            audit=load(fusion)
            if audit['source_sha256']!=digest:raise ValueError('Alternate evidence source differs')
            expected={Path(r['path']).resolve():r['sha256']for r in audit['inputs']}
            manifest=Path(audit['view_manifest']).resolve()
            if expected.get(manifest)!=sha(manifest):raise ValueError('Fixed view manifest was modified')
            inputs.extend([fusion,manifest]);views=[]
            for view in load(manifest):
                folder=Path(view['case']);files=[folder/n for n in ['source.png','layout.json','source.reading.json']]
                if view.get('source_sha256')!=digest or sha(files[0])!=digest:raise ValueError('Fixed view pixels differ')
                if any(expected.get(f.resolve())!=sha(f)for f in files):raise ValueError('Retained fixed view was modified')
                views.append(dict(size=view['size'],layout=load(files[1]),tokens=load(files[2])['tokens']));inputs.extend(files)
            return views,inputs
        parent=next((case/n for n in ['clef-revision-audit.json','tie-revision-audit.json']if(case/n).exists()),None)
        if parent is None:return [],inputs
        inputs.append(parent);case=Path(load(parent)['base_case'])
    raise ValueError('Source-case provenance did not reach its original fixed views')


def export(previous,out):
    previous,out=Path(previous).resolve(),Path(out).resolve()
    if out.exists():raise ValueError('Use a fresh output directory')
    old=load(previous/'audit.json');candidate=previous/'candidate.musicxml'
    if sha(candidate)!=old['candidate_sha256']:raise ValueError('Base candidate changed since export')
    case=Path(old['case']);geometry=Path(old['geometry_dir']);digest=sha(case/'source.png');meta=geometry/'geometry-audit.json'
    if meta.exists():
        g=load(meta)
        if g.get('image_sha256')!=digest:raise ValueError('Geometry source pixels differ')
        if g.get('segmentation_sha256')and g['segmentation_sha256']!=sha(geometry/'segmentation.json'):
            raise ValueError('Independent geometry was modified')
    elif not(geometry/'source.png').exists()or sha(geometry/'source.png')!=digest:
        raise ValueError('Legacy geometry requires identical source pixels')
    gray=cv2.imread(str(case/'source.png'),0);layout=load(case/'layout.json');tokens=load(case/'source.reading.json')['tokens']
    segmentation=load(geometry/'segmentation.json');cv2.setRNGSeed(0)
    graph=detect(gray,segmentation);groups=discover(gray,graph)
    views,view_inputs=load_fixed_views(case,digest);support=corroborate(layout,tokens,views)
    proposed=plan(gray,layout,tokens,segmentation,E.parse(candidate).getroot(),old['combined_native_owners'],
                  dict(groups=groups['groups'],unit=graph['unit']),support)
    revised,transaction=rewrite(candidate.read_bytes(),proposed['proposals'])
    inputs=[candidate,previous/'audit.json',case/'source.png',case/'layout.json',case/'source.reading.json',
            geometry/'segmentation.json',meta if meta.exists()else geometry/'source.png']
    inputs.extend(view_inputs)
    audit=dict(combined_native_owners=old['combined_native_owners'],additions=[],
        source_export_audit=str(previous/'audit.json'),source_export_audit_sha256=sha(previous/'audit.json'),
        source_timing_plan=proposed,source_timing_transaction=transaction,
        existing_field_corroboration=support,fixed_views_only_corroborate_existing_fields=True,
        inputs=[dict(path=str(p),sha256=sha(p))for p in inputs],source_sha256=digest,
        layout_and_original_tokens_unchanged=True,manual_transcription_used=False,
        experimental=True,whole_score_accuracy_verified=False)
    # Reuse the current visibility-aware MusicXML/MEI renderer without running lyric inference again.
    spec=importlib.util.spec_from_file_location('renderer107',ROOT/'round90/recognize_page.py')
    renderer=importlib.util.module_from_spec(spec);spec.loader.exec_module(renderer)
    def resolved(*args):return E.fromstring(revised),audit
    function=types.FunctionType(renderer.export.__code__,{**renderer.export.__globals__,'attach':resolved},
                                renderer.export.__name__,renderer.export.__defaults__)
    result=function(case,candidate,geometry,old['rows'],out)
    target=out/'candidate.musicxml'
    if E.tostring(E.parse(target).getroot())!=E.tostring(E.fromstring(revised)):
        raise ValueError('Renderer changed the revised musical tree')
    # Keep exact prior bytes for untouched pages; import/render used the identical tree.
    target.write_bytes(revised);result['candidate_sha256']=sha(target)
    (out/'audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
    (out/'source-beams.json').write_text(json.dumps(graph,indent=2),encoding='utf8')
    (out/'source-subgroups.json').write_text(json.dumps(groups,indent=2),encoding='utf8')
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--from-page-export',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True);a=p.parse_args();result=export(a.from_page_export,a.out)
    print(json.dumps(dict(candidate=result['candidate'],groups=len(result['source_timing_plan']['proposals']),
                          changed_notes=len(result['source_timing_transaction']['changed_notes']))))
