"""Local OCR probe. Reads image manifest only, never evaluation answers."""
import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

# Preserve the existing OpenCV-compatible NumPy for this isolated process.
import numpy

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--engine', choices=['vl', 'mobile', 'server'], required=True)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(exist_ok=False)
    manifest = json.loads(args.manifest.read_text(encoding='utf-8'))
    for row in manifest['cases']:
        assert 'expected' not in row and 'written' not in row
        assert sha(row['image']) == row['image_sha256']
    assert manifest['recognition_prompt'] == 'OCR:'
    prompt = manifest['recognition_prompt']

    if args.engine == 'vl':
        os.environ['HF_HUB_OFFLINE'] = '1'
        os.environ['TRANSFORMERS_OFFLINE'] = '1'
        sys.path.insert(0, str(HERE / 'runtime-deps'))
        import torch
        import transformers
        from PIL import Image
        from transformers import AutoModelForImageTextToText, AutoProcessor
        torch.set_num_threads(2)
        model_path = HERE / 'paddleocr-vl-1.6'
        model, loading = AutoModelForImageTextToText.from_pretrained(
            model_path, dtype=torch.bfloat16, local_files_only=True,
            attn_implementation='sdpa', output_loading_info=True)
        assert not loading.get('missing_keys'), loading
        assert not loading.get('mismatched_keys') and not loading.get('error_msgs'), loading
        model = model.to('cuda').eval()
        processor = AutoProcessor.from_pretrained(model_path, local_files_only=True)
        model_info = {'loading': {k: sorted(v) if isinstance(v, set) else v
                                  for k, v in loading.items()}, 'transformers': transformers.__version__,
                      'numpy': numpy.__version__, 'torch': torch.__version__,
                      'device': torch.cuda.get_device_name(),
                      'weights_sha256': sha(model_path / 'model.safetensors'),
                      'source': json.loads((HERE / 'model-source-v1.json').read_text(encoding='utf-8'))}
        (out / 'loaded-model.json').write_text(json.dumps(model_info, indent=2), encoding='utf-8')

        def recognize(path):
            image = Image.open(path).convert('RGB')
            messages = [{'role': 'user', 'content': [
                {'type': 'image', 'image': image}, {'type': 'text', 'text': prompt}]}]
            inputs = processor.apply_chat_template(
                messages, add_generation_prompt=True, tokenize=True,
                return_dict=True, return_tensors='pt',
                images_kwargs={'size': dict(processor.image_processor.size)}).to(model.device)
            length = inputs['input_ids'].shape[-1]
            with torch.inference_mode():
                answer = model.generate(**inputs, max_new_tokens=160,
                                        do_sample=False, use_cache=True)
            generated = answer[0, length:]
            return {'text': processor.decode(generated, skip_special_tokens=True),
                    'generated_tokens': len(generated),
                    'truncated_at_limit': len(generated) >= 160,
                    'not_a_calibrated_ocr_confidence': True}

    else:
        sys.path.insert(0, str(ROOT / 'round89'))
        from extract_lyrics import engine
        ocr = engine(args.engine == 'server')

        def recognize(path):
            import cv2
            view = cv2.imread(str(path))
            answer = ocr(view, use_det=False, use_cls=False, use_rec=True)
            return {'text': ''.join(answer.txts or []),
                    'raw_scores': [float(v) for v in answer.scores],
                    'not_a_calibrated_ocr_confidence': True}

    answers = []
    for case in manifest['cases']:
        started = time.monotonic()
        result = recognize(case['image'])
        assert sha(case['image']) == case['image_sha256']
        record = {'id': case['id'], 'image': case['image'],
                  'image_sha256': case['image_sha256'], 'kind': case['kind'],
                  'seconds': round(time.monotonic() - started, 3), **result}
        answers.append(record)
        (out / 'progress.json').write_text(json.dumps(answers, ensure_ascii=False, indent=2), encoding='utf-8')
        print(json.dumps(record, ensure_ascii=False), flush=True)
    (out / 'results.json').write_text(json.dumps({
        'engine': args.engine, 'manifest': str(args.manifest.resolve()),
        'manifest_sha256': sha(args.manifest), 'answers': answers,
        'manual_reference_read': False, 'all_source_images_unchanged': True,
        'musicxml_modified': False, 'general_goal_complete': False}, ensure_ascii=False, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
