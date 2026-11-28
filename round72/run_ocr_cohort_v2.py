"""Local Chinese OCR hypotheses and CTC character boxes for every source page.

Raw OCR text includes nonlyrics and uncertain detections. It is not a lyric
accuracy certificate and is never silently converted into a reference.
"""
import argparse
import hashlib
import importlib.metadata
import json
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sha = lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
load = lambda p:json.loads(Path(p).read_text(encoding='utf-8'))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--version', choices=['v4-mobile','v5-server'], default='v4-mobile')
    a = ap.parse_args()
    out = a.out.resolve()
    out.mkdir(exist_ok=False)
    from rapidocr import RapidOCR
    from rapidocr.utils.typings import OCRVersion,ModelType
    import rapidocr
    params = {'EngineConfig.onnxruntime.intra_op_num_threads':2,
              'EngineConfig.onnxruntime.inter_op_num_threads':2,
              'Global.log_level':'warning', 'Global.max_side_len':4096,
              'Global.text_score':0.0,
              'Global.return_word_box':True, 'Global.return_single_char_box':True,
              'Global.font_path':'C:/Windows/Fonts/msyh.ttc'}
    if a.version=='v5-server':
        params.update({'Rec.ocr_version':OCRVersion.PPOCRV5, 'Rec.model_type':ModelType.SERVER})
    engine = RapidOCR(params=params)
    from omegaconf import OmegaConf
    (out/'resolved-config.yaml').write_text(OmegaConf.to_yaml(engine.cfg), encoding='utf-8')
    package = Path(rapidocr.__file__).parent
    files = sorted(set(package.rglob('*.py'))|set(package.rglob('*.onnx'))|{package/'config.yaml',Path(__file__).resolve()})
    frozen = [{'path':str(p),'sha256':sha(p)} for p in files]
    (out/'frozen-inputs.json').write_text(json.dumps(frozen, indent=2))
    (out/'engine.json').write_text(json.dumps({'rapidocr':importlib.metadata.version('rapidocr'),
                                              'params':{k:(v.value if hasattr(v,'value') else v) for k,v in params.items()},'fully_local':True,'character_boxes_are_CTC_estimates':True},indent=2))
    rows = []
    for source in load(ROOT/'round72/page-inputs.json'):
        folder = out/source['work']/f'page-{source["page"]:02}'
        folder.mkdir(parents=True)
        started = time.perf_counter()
        row = {**source,'completed':False,'text_accuracy_verified':False}
        assert sha(source['image'])==source['sha256']
        try:
            result = engine(source['image'])
            lines = []
            if result.txts is not None:
                for i,(text,score,box) in enumerate(zip(result.txts,result.scores,result.boxes)):
                    chars = []
                    if len(result.word_results)==len(result.txts):
                        for word,confidence,points in result.word_results[i]:
                            chars.append({'text':word,'confidence':float(confidence),'box':points.tolist() if hasattr(points,'tolist') else points})
                    lines.append({'id':i,'text':text,'confidence':float(score),'box':box.tolist(),
                                  'characters':chars, 'character_text_complete':''.join(c['text'] for c in chars).replace(' ','')==text.replace(' ','')})
            (folder/'ocr.json').write_text(json.dumps({'source':source,'lines':lines,
                                                      'not_all_text_is_lyrics':True,'source_text_verified':False},ensure_ascii=False,indent=2),encoding='utf-8')
            (folder/'text.txt').write_text('\n'.join(line['text'] for line in lines),encoding='utf-8')
            row.update(completed=True, lines=len(lines), characters=sum(len(l['text']) for l in lines),
                       cjk_characters=sum('\u4e00'<=c<='\u9fff' for l in lines for c in l['text']),
                       low_confidence_lines=sum(l['confidence']<0.8 for l in lines),
                       lines_with_incomplete_character_boxes=sum(not l['character_text_complete'] for l in lines),
                       result=str(folder/'ocr.json'))
        except Exception:
            row['failure'] = traceback.format_exc()
            (folder/'failure.txt').write_text(row['failure'],encoding='utf-8')
        row['seconds'] = round(time.perf_counter()-started,2)
        rows.append(row)
        (out/'progress.json').write_text(json.dumps({'attempted':len(rows),'expected':28,'pages':rows},indent=2))
        print(json.dumps({k:v for k,v in row.items() if k not in ['failure','image','sha256','result']},ensure_ascii=False),flush=True)
    assert all(sha(r['path'])==r['sha256'] for r in frozen)
    (out/'results.json').write_text(json.dumps({'attempted':len(rows),'expected':28,'pages':rows,
                                              'all_frozen_inputs_unchanged':True,'general_goal_complete':False},indent=2))


if __name__=='__main__':
    main()
