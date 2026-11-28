"""Read printed meter inheritance from a verified complete original PDF baseline."""
import copy,json
from pathlib import Path
import cv2
from source_meter_context import validate_sources,match_start_token
from source_meter_numeric_words import detect
from source_document_ties import sha

def read(case):
    case=Path(case).resolve();manifest_path=case.parent/'manifest.json';manifest=json.loads(manifest_path.read_text());pages=[{'page':r['page'],'case':r['directory']}for r in manifest['pages']];identity=validate_sources(pages);state=None;history=[];inputs={manifest_path,Path(manifest['source'])};selected=None
    for row in pages:
        folder=Path(row['case']);inputs|={folder/'source.png',folder/'segmentation.json',folder/'tokens.json'};seg=json.loads((folder/'segmentation.json').read_text());tt=json.loads((folder/'tokens.json').read_text());glyphs=detect(cv2.imread(str(folder/'source.png'),0),seg);flat=[t for voice in tt for t in voice];tokens=[t for t in flat if t['rhythm'].startswith('timeSignature')];upper=seg['staffs'][0];lower=seg['staffs'][1];ys=[p[1]for p in upper['points'][0]['source_lines']];bottom=max(p[1]for p in lower['points'][0]['source_lines']);u=(ys[-1]-ys[0])/4;music=[t['image_coordinates'][0]for t in flat if t.get('image_coordinates')and t['rhythm'].startswith(('note','rest'))and ys[0]-5*u<t['image_coordinates'][1]<bottom+5*u];first=min(music)if music else None;accepted=glyphs['accepted'];starts=[g for g in accepted if g['staff_index']<2 and first is not None and g['x']<first];others=[g for g in accepted if g not in starts];kinds={(g['numerator'],g['denominator'])for g in starts};reasons=[]
        if len(kinds)==1 and not others and all(match_start_token(t,starts)is not None for t in tokens):
            n,d=next(iter(kinds));state={'numerator':n,'denominator':d,'established_page':row['page'],'actual_glyphs':starts,'source_sha256':sha(folder/'source.png')}
        elif tokens or accepted:state=None;reasons.append('unconfirmed_or_midpage_meter_change')
        suspicious=[r for r in glyphs['review']if r['upper']['classification']['accepted']or r['lower']['classification']['accepted']or r.get('basis')=='actual_stacked_numeric_words_shape_and_five_line_geometry']
        if suspicious:state=None;reasons.append('partly_readable_meter_requires_review')
        history.append({'page':row['page'],'source_sha256':sha(folder/'source.png'),'accepted_start_glyphs':starts,'other_glyphs':others,'review':reasons,'inherited':state is not None and state['established_page']!=row['page']})
        if folder.resolve()==case:selected={'accepted':state is not None,'meter':copy.deepcopy(state),'page':row['page'],'history':copy.deepcopy(history),'absence_of_unreadable_meter_changes_certified':False,'reference_used':False}
    if selected is None:raise AssertionError('Target page is not a unique original document page')
    selected.update(document_identity=identity,source_inputs=[{'path':str(p),'sha256':sha(p)}for p in sorted(inputs)]);return selected
