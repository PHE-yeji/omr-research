"""New owning reading with source-proved opening/carry clef values."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import shutil
import sys
from xml.etree import ElementTree as E

from clef_state import revise_context
from clef_evidence import collect
from clef_contract import require_only_pitch_clef_delta

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'round73'))
from copisteria_replay import reading
from copisteria import write

load=lambda p:json.loads(Path(p).read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def revise(case,geometry,out):
    case,geometry,out=[Path(p).resolve()for p in [case,geometry,out]]
    if out.exists():raise ValueError('Use a fresh output directory')
    digest=sha(case/'source.png');ga=geometry/'geometry-audit.json'
    if ga.exists():
        meta=load(ga)
        if meta.get('image_sha256')!=digest:raise ValueError('Independent geometry source differs')
        if meta.get('segmentation_sha256')and meta['segmentation_sha256']!=sha(geometry/'segmentation.json'):
            raise ValueError('Independent geometry was modified')
    elif not(geometry/'source.png').exists()or sha(geometry/'source.png')!=digest:
        raise ValueError('Historical geometry must retain identical source pixels')
    before=write.write(reading(case))
    if E.tostring(E.fromstring(before))!=E.tostring(E.parse(case/'source.musicxml').getroot()):
        raise ValueError('Owning original reading does not replay')
    import cv2
    gray=cv2.imread(str(case/'source.png'),0);layout=load(case/'layout.json');original=load(case/'source.reading.json')
    proofs,prefix,summary=collect(gray,layout,original['tokens'],load(geometry/'segmentation.json'))
    tokens,audit=revise_context(layout,original['tokens'],proofs,prefix)
    # The pure state machine may visit other staves but has no positive glyph
    # evidence outside the explicitly examined candidate staves.
    restored=copy.deepcopy(tokens)
    for change in audit['changes']:restored[str(change['measure_symbol'])]['clef']['v']=change['old_value']
    assert restored==original['tokens']
    out.mkdir(parents=True)
    for name in ['source.png','original.png','layout.json','source.reading.json','source.musicxml']:
        if(case/name).is_file():shutil.copy2(case/name,out/name)
    if audit['changes']:
        (out/'source.reading.json').write_text(json.dumps({**original,'tokens':tokens}),encoding='utf8')
        xml=write.write(reading(out))
        require_only_pitch_clef_delta((case/'source.musicxml').read_bytes(),xml)
        (out/'source.musicxml').write_text(xml,encoding='utf8')
    assert(case/'layout.json').read_bytes()==(out/'layout.json').read_bytes()
    assert E.tostring(E.fromstring(write.write(reading(out))))==E.tostring(E.parse(out/'source.musicxml').getroot())
    inputs=[case/n for n in ['source.png','layout.json','source.reading.json','source.musicxml']]+[geometry/'segmentation.json']
    result=dict(**audit,**summary,proofs=proofs,prefix_evidence=prefix,base_case=str(case),case=str(out),
                geometry_dir=str(geometry),candidate=str(out/'source.musicxml'),source_sha256=digest,
                inputs=[dict(path=str(p),sha256=sha(p))for p in inputs],
                original_predictions_preserved=True,layout_and_internal_clef_tokens_exact=True,
                token_delta_only_proved_start_clef_values=True,manual_reference_used=False,
                whole_score_accuracy_verified=False,experimental=True)
    (out/'clef-revision-audit.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--case',required=True,type=Path)
    p.add_argument('--geometry-dir',required=True,type=Path);p.add_argument('--out',required=True,type=Path)
    a=p.parse_args();result=revise(a.case,a.geometry_dir,a.out)
    print(json.dumps(dict(candidate=result['candidate'],start_clef_revisions=len(result['changes']),experimental=True)))
