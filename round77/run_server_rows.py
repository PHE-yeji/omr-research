"""Read all184 original baseline crops with the local server model and x maps."""
import hashlib
import json
import sys
import time
from pathlib import Path
import rapidocr
from rapidocr import RapidOCR
from rapidocr.utils.typings import OCRVersion,ModelType

ROOT=Path(__file__).resolve().parents[1];ROUND=ROOT/'round77'
sys.path.insert(0,str(ROOT/'round75'))
import source_lyric_spacing as owning
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

if __name__=='__main__':
    out=ROUND/'server-rows-v1';out.mkdir(exist_ok=False)
    owning._engine=RapidOCR(params={'EngineConfig.onnxruntime.intra_op_num_threads':2,
        'EngineConfig.onnxruntime.inter_op_num_threads':2,'Global.text_score':0.0,'Global.return_word_box':True,
        'Global.return_single_char_box':True,'Global.log_level':'warning','Global.font_path':'C:/Windows/Fonts/msyh.ttc',
        'Rec.ocr_version':OCRVersion.PPOCRV5,'Rec.model_type':ModelType.SERVER})
    model=Path(owning.engine().text_rec.session.session._model_path)
    files=[Path(__file__).resolve(),ROOT/'round75/source_lyric_spacing.py',model]
    files+=list(Path(rapidocr.__file__).parent.rglob('*.py'))
    files+=list((ROOT/'round72/lyric-rows-v4').glob('*/page-*/rows.json'))
    files+=list((ROOT/'round72/pages').glob('*/page-*/source.png'))
    frozen=[{'path':str(p.resolve()),'sha256':sha(p)}for p in files]
    (out/'frozen-inputs.json').write_text(json.dumps(frozen,indent=2))
    records=[]
    for p in load(ROOT/'round72/page-inputs.json'):
        work,page=p['work'],p['page'];folder=f'{work}/page-{page:02}';started=time.perf_counter()
        original=load(ROOT/'round72/lyric-rows-v4'/folder/'rows.json')
        target=out/folder;target.mkdir(parents=True)
        rows=[owning.recognize_row(p['image'],row,target/f'row-{i:03}')for i,row in enumerate(original['rows'])]
        (target/'rows.json').write_text(json.dumps({**original,'rows':rows,'model_path':str(model),
            'model_sha256':sha(model),'full_lyric_accuracy_verified':False},ensure_ascii=False,indent=2),encoding='utf-8')
        record={'work':work,'page':page,'rows':len(rows),'rows_path':str((target/'rows.json').resolve()),
            'rows_sha256':sha(target/'rows.json'),'seconds':round(time.perf_counter()-started,2)}
        records.append(record);(out/'progress.json').write_text(json.dumps(records,indent=2));print(json.dumps(record),flush=True)
    assert all(sha(r['path'])==r['sha256']for r in frozen)
    (out/'results.json').write_text(json.dumps({'pages':records,'rows':sum(r['rows']for r in records),
        'reference_used':False,'full_lyric_accuracy_verified':False},indent=2))
