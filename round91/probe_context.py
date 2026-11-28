"""Advisory experiment: pinned local MLM over source-bound OCR alternatives.

No MusicXML or source OCR is changed. Expected control answers are used only
after inference. Song reference transcriptions are never opened.
"""
import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

import cv2
import torch
from transformers import AutoModelForMaskedLM, AutoTokenizer

ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT / 'round77'), str(ROOT / 'round76'), str(ROOT / 'round75')]
from source_positions import refine_row


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def cjk(text):
    return len(text) == 1 and '\u4e00' <= text <= '\u9fff'


class Context:
    def __init__(self, path):
        torch.set_num_threads(2)
        self.tokenizer = AutoTokenizer.from_pretrained(path, local_files_only=True)
        self.model, info = AutoModelForMaskedLM.from_pretrained(
            path, local_files_only=True, output_loading_info=True)
        # Tied decoder weights are handled by transformers during loading.
        # Any actual unfilled MLM parameter makes this experiment invalid.
        assert not info['missing_keys'], info
        assert not info['mismatched_keys'] and not info['error_msgs'], info
        self.info = info
        self.model.eval()

    def score(self, text, index, choices):
        assert cjk(text[index]) and choices
        choices = sorted(set(choices))
        assert all(cjk(c) for c in choices)
        assert self.tokenizer.mask_token not in text
        masked = text[:index] + self.tokenizer.mask_token + text[index + 1:]
        inputs = self.tokenizer(masked, return_tensors='pt', truncation=False)
        assert inputs['input_ids'].shape[1] <= self.model.config.max_position_embeddings
        positions = (inputs['input_ids'][0] == self.tokenizer.mask_token_id).nonzero().flatten()
        assert len(positions) == 1
        ids = [self.tokenizer.encode(c, add_special_tokens=False) for c in choices]
        unsupported = [c for c, encoded in zip(choices, ids)
                       if len(encoded) != 1 or encoded[0] == self.tokenizer.unk_token_id]
        if unsupported:
            return {'masked_ocr_context': masked, 'candidate_log_probabilities': {},
                    'preferred_existing_candidate': None,
                    'unscorable_candidates': unsupported,
                    'reason': 'model_vocabulary_cannot_compare_all_source_candidates',
                    'not_visual_confidence': True, 'automatic_source_edit': False}
        with torch.inference_mode():
            logp = self.model(**inputs).logits[0, positions[0]].log_softmax(dim=-1)
        result = {c: float(logp[i[0]]) for c, i in zip(choices, ids)}
        return {'masked_ocr_context': masked, 'candidate_log_probabilities': result,
                'preferred_existing_candidate': max(result, key=result.get),
                'not_visual_confidence': True, 'automatic_source_edit': False}


def candidates(row, gray):
    """Bind each raw view through its saved inverse map to original ink."""
    views = [('mobile', row.get('mobile_view')), ('server', row.get('server_view'))]
    views += [(f'tight-{i}', d['spacing_view'])
              for i, d in enumerate(row.get('tight_band_views', []))]
    result = {}
    files = []
    for label, view in views:
        if not view:
            continue
        path = Path(view['view']).with_name('row.json')
        raw = load(path)
        files.append(path)
        refined = refine_row(raw, gray)
        for segment in refined['segments']:
            for char in segment['characters']:
                proof = char.get('source_glyph_proof')
                if not proof or not cjk(char['text']):
                    continue
                key = tuple(proof['box'])
                result.setdefault(key, []).append({
                    'text': char['text'], 'ocr_score': char['confidence'],
                    'view': label, 'raw_file': str(path),
                    'ink_pixels': proof['ink_pixels'],
                    'height': proof['height'], 'width': proof['width']})
    return result, files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(exist_ok=False)
    plan = load(HERE / 'context-study-plan.json')
    for case in plan['controls']:
        assert case['text'][case['index']] == case['written']
    model = Context(HERE / 'bert-base-chinese')
    manifest = [{'path': str(p), 'sha256': sha(p), 'bytes': p.stat().st_size}
                for p in (HERE / 'bert-base-chinese').iterdir() if p.is_file()]
    (out / 'loaded-model.json').write_text(json.dumps({
        'source': load(HERE / 'context-model-source-v1.json'),
        'loading_info': model.info, 'files': manifest,
        'plan_sha256': sha(HERE / 'context-study-plan.json')}, indent=2), encoding='utf-8')

    controls = []
    for case in plan['controls']:
        scored = model.score(case['text'], case['index'], case['candidates'])
        controls.append({**case, **scored,
                         'preferred_equals_written': scored['preferred_existing_candidate'] == case['written']})
    (out / 'unrelated-controls.json').write_text(json.dumps(controls, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'controls': len(controls), 'correct': sum(c['preferred_equals_written'] for c in controls)}, ensure_ascii=False), flush=True)

    pages = []
    cohort = load(ROOT / 'round90/current-exports32-v1/results.json')['pages']
    for item in cohort:
        candidate = Path(item['candidate'])
        audit = load(candidate.with_name('audit.json'))
        rows_path = Path(audit['rows'])
        source = Path(audit['case']) / 'source.png'
        frozen = [candidate, rows_path, source]
        hashes = {str(p): sha(p) for p in frozen}
        gray = cv2.imread(str(source), 0)
        reviews = []
        for row in load(rows_path)['rows']:
            by_box, view_files = candidates(row, gray)
            for p in view_files:
                hashes[str(p)] = sha(p)
            tokens = [c for s in row['segments'] for c in s['characters']]
            text = ''.join(c['text'] for c in tokens)
            offset = 0
            for token in tokens:
                at = offset
                offset += len(token['text'])
                proof = token.get('source_glyph_proof')
                if not proof or not cjk(token['text']):
                    continue
                evidence = [e for e in by_box.get(tuple(proof['box']), [])
                            if all(e[k] == proof[k] for k in ['ink_pixels', 'height', 'width'])]
                options = {token['text']} | {e['text'] for e in evidence}
                if token['confidence'] >= .85 and len(options) == 1:
                    continue
                scored = model.score(text, at, options)
                reviews.append({'row_id': row['row_id'], 'source_box': proof['box'],
                                'raw_text': token['text'], 'ocr_score': token['confidence'],
                                'source_glyph_proof': proof,
                                'source_bound_alternatives': evidence, **scored})
        assert all(sha(Path(p)) == digest for p, digest in hashes.items())
        page = {'candidate': str(candidate), 'source': str(source),
                'rows': str(rows_path), 'reviews': reviews,
                'inputs': [{'path': p, 'sha256': h} for p, h in hashes.items()],
                'all_inputs_unchanged': True}
        pages.append(page)
        (out / 'progress.json').write_text(json.dumps(pages, ensure_ascii=False, indent=2), encoding='utf-8')
        print(json.dumps({'candidate': str(candidate), 'review_characters': len(reviews)}, ensure_ascii=False), flush=True)

    groups = {}
    for kind in sorted({c['kind'] for c in controls}):
        matching = [c for c in controls if c['kind'] == kind]
        groups[kind] = {'correct': sum(c['preferred_equals_written'] for c in matching), 'total': len(matching)}
    result = {'pages': pages, 'pages_evaluated': len(pages),
              'control_groups': groups,
              'review_characters': sum(len(p['reviews']) for p in pages),
              'automatic_source_changes': 0,
              'context_only_correction_rejected': any(not c['preferred_equals_written'] for c in controls if c['kind'] != 'ordinary'),
              'all_original_musicxml_and_ocr_unchanged': True,
              'manual_song_transcriptions_read': False,
              'general_goal_complete': False}
    (out / 'results.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({k: v for k, v in result.items() if k != 'pages'}, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
