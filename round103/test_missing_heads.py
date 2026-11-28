import copy
import hashlib
from pathlib import Path
import tempfile
import unittest

from missing_heads import recover, verify_sources


def fixture():
    measure = dict(i=0, cls='measure', box=[0, 80, 300, 120], staff=0, bar=0)
    note = dict(i=1, cls='note_eighth', box=[44, 95, 56, 105], staff=0, bar=0)
    staff = dict(sp=10, y0=80, y1=120, x0=0, x1=300, bars=[0], system=0, pos=0)
    native = dict(width=320, height=200, syms=[measure, note], staves=[staff], systems=[])
    alternate = copy.deepcopy(native)
    alternate['syms'].append(dict(i=7, cls='note_eighth', box=[94, 95, 106, 105], staff=0, bar=0))
    token = dict(real={'p': .999}, cls={'v': 'note_eighth', 'p': .999},
                 pos={'v': 0, 'p': .999}, voice={'v': 1, 'p': .999},
                 alter={'v': 'key', 'p': .999}, grace={'v': 'none', 'p': .999}, chord=0.0)
    nt = {'0': {}, '1': copy.deepcopy(token)}
    at = {**copy.deepcopy(nt), '7': copy.deepcopy(token)}
    gray = [[255] * 320 for _ in range(200)]
    for y in range(95, 106):
        for x in range(94, 107):
            gray[y][x] = 0
    return native, nt, alternate, at, [{'center': [100, 100]}], gray


class MissingHeadTests(unittest.TestCase):
    def test_appends_source_supported_head_without_mutating_original_symbols_or_tokens(self):
        args = fixture(); before = copy.deepcopy(args)
        layout, tokens, audit = recover(*args)
        self.assertEqual(len(audit['added']), 1)
        self.assertEqual(layout['syms'][:-1], args[0]['syms'])
        self.assertEqual(layout['syms'][-1]['i'], 2)
        self.assertEqual(tokens['2'], args[3]['7'])
        self.assertEqual({k: tokens[k] for k in args[1]}, args[1])
        self.assertEqual(args, before)

    def test_alternate_wrong_accidental_on_existing_note_does_not_replace_native(self):
        args = list(fixture()); args[3]['1']['alter']['v'] = -1
        _, tokens, _ = recover(*args)
        self.assertEqual(tokens['1']['alter']['v'], 'key')

    def test_existing_native_head_is_never_duplicated_or_promoted(self):
        args = list(fixture()); args[0]['syms'][1]['box'] = [94, 95, 106, 105]
        args[1]['1']['real']['p'] = 0.1
        self.assertEqual(recover(*args)[2]['added'], [])

    def test_conflicting_native_rest_is_not_overlaid_with_a_new_note(self):
        args = list(fixture()); args[0]['syms'][1].update(cls='rest_eighth', box=[94, 95, 106, 105])
        self.assertEqual(recover(*args)[2]['added'], [])

    def test_independent_head_must_exist_and_be_unique(self):
        for heads in [[], [{'center': [100, 100]}, {'center': [100.1, 100]}]]:
            args = list(fixture()); args[4] = heads
            self.assertEqual(recover(*args)[2]['added'], [])

    def test_competing_alternate_symbols_cannot_claim_one_independent_head_twice(self):
        args = list(fixture()); other = copy.deepcopy(args[2]['syms'][-1]); other['i'] = 8
        args[2]['syms'].append(other); args[3]['8'] = copy.deepcopy(args[3]['7'])
        self.assertEqual(recover(*args)[2]['added'], [])

    def test_repeated_append_is_idempotent(self):
        args = list(fixture()); layout, tokens, _ = recover(*args)
        second, second_tokens, audit = recover(layout, tokens, *args[2:])
        self.assertEqual(second, layout)
        self.assertEqual(second_tokens, tokens)
        self.assertEqual(audit['added'], [])

    def test_image_dimensions_and_native_symbol_ids_are_validated(self):
        args = list(fixture()); args[2]['width'] += 1
        with self.assertRaises(ValueError): recover(*args)
        args = list(fixture()); args[0]['syms'][1]['i'] = 10
        with self.assertRaises(ValueError): recover(*args)

    def test_erased_source_and_staff_line_only_cannot_supply_notehead(self):
        for line in [False, True]:
            args = list(fixture()); args[5] = [[255] * 320 for _ in range(200)]
            if line:
                for x in range(320): args[5][100][x] = 0
            self.assertEqual(recover(*args)[2]['added'], [])

    def test_uncertain_voice_accidental_or_position_is_not_added(self):
        for field in ['real', 'cls', 'voice', 'alter', 'pos']:
            args = list(fixture()); args[3]['7'][field]['p'] = .5
            self.assertEqual(recover(*args)[2]['added'], [], field)

    def test_staff_mismatch_and_source_position_disagreement_are_rejected(self):
        for field, value in [('y0', 110), ('sp', 20)]:
            args = list(fixture()); args[2]['staves'][0][field] = value
            self.assertEqual(recover(*args)[2]['added'], [])
        args = list(fixture()); args[3]['7']['pos']['v'] = 4
        self.assertEqual(recover(*args)[2]['added'], [])

    def test_no_hollow_or_grace_or_ambiguous_chord_reinterpretation(self):
        for change in ['hollow', 'grace', 'chord']:
            args = list(fixture())
            if change == 'hollow':
                args[2]['syms'][-1]['cls'] = 'note_half'; args[3]['7']['cls']['v'] = 'note_half'
            elif change == 'grace': args[3]['7']['grace']['v'] = 'grace'
            else: args[3]['7']['chord'] = .5
            self.assertEqual(recover(*args)[2]['added'], [])

    def test_source_image_and_geometry_hashes_must_agree(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp) / 'a.png', Path(tmp) / 'b.png'
            a.write_bytes(b'original'); b.write_bytes(b'different')
            digest = hashlib.sha256(a.read_bytes()).hexdigest()
            with self.assertRaises(ValueError): verify_sources(a, b, {'image_sha256': digest})
            b.write_bytes(a.read_bytes())
            with self.assertRaises(ValueError): verify_sources(a, b, {'image_sha256': '0' * 64})
            self.assertEqual(verify_sources(a, b, {'image_sha256': digest}), digest)


if __name__ == '__main__':
    unittest.main()
