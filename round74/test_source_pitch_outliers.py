"""Direct original-image controls, never imported by the recognition adapter."""
import argparse
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'round73'),str(ROOT.parent/'optimal-omr/scripts')]
from xml_events import analyze
ap=argparse.ArgumentParser()
ap.add_argument('--legacy',action='store_true')
ap.add_argument('--out',type=Path,required=True)
a=ap.parse_args()
a.out.mkdir(exist_ok=False)
controls={4:{151:('E',-1,3),152:('A',-1,3)},
          6:{134:('A',-1,3),173:('B',-1,3),174:('G',0,3)}}
checks=[]
for page,reference in controls.items():
    case=ROOT/f'round73/copisteria-first-v1/jiewo/page-{page:02}'
    candidate=case/'source.musicxml'
    if not a.legacy:
        from source_pitch_with_actual_clef import correct
        target=a.out/f'page-{page:02}'
        audit=correct(case,ROOT/f'round72/homr-first-v1/jiewo/page-{page:02}/segmentation.json',target)
        candidate=target/'candidate.musicxml'
        checks.append({'name':f'page-{page}-all-clocks-counts-and-source-owners-retained',
                       'passed':audit['all_music_events_preserved_except_source_proved_pitch_fields']})
    root=ET.parse(candidate).getroot();notes=list(root.iter('note'))
    for ordinal,expected in reference.items():
        n=notes[ordinal]
        observed=(n.findtext('pitch/step'),int(n.findtext('pitch/alter','0')),int(n.findtext('pitch/octave')))
        checks.append({'name':f'page-{page}-source-note-{ordinal}',
                       'expected':expected,'observed':observed,'passed':observed==expected})
    checks.append({'name':f'page-{page}-no-out-of-range-pitched-octave',
                   'passed':all(0<=int(n.findtext('pitch/octave'))<=9 for n in notes if n.find('pitch')is not None)})
if not a.legacy:
    import cv2
    from source_pitch_with_actual_clef import propose
    case=ROOT/'round73/copisteria-first-v1/jiewo/page-06'
    seg=ROOT/'round72/homr-first-v1/jiewo/page-06/segmentation.json'
    gray=cv2.imread(str(case/'source.png'),0)
    gray[1350:1510,240:345]=255
    plan=propose(case,seg,gray=gray)
    checks.append({'name':'source-bass-clef-erased-does-not-use-decoder-sign',
                   'passed':not any(c['source_staff']==5 for c in plan['changes'])})
result={'checks':checks,'all_passed':all(c['passed']for c in checks),
        'reference_basis':'direct visual original-score pitch transcription',
        'whole_score_perfect_support_verified':False}
(a.out/'results.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
assert result['all_passed']
