import copy
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as E

import cv2

from native_music import chord_plan, write_case, ROOT


def example(work='jiewo', page=5):
    audit = json.loads((ROOT / f'round95/current-exports32-v1/{work}/page-{page:02}/audit.json').read_text(encoding='utf-8'))
    return Path(audit['case']), Path(audit['geometry_dir']) / 'segmentation.json'


class NativeMusicTests(unittest.TestCase):
    def test_actual_shared_stem_corrects_native_chord_flag(self):
        plan = chord_plan(*example())
        self.assertTrue(any(p['root_symbol'] == 82 and 54 in p['member_symbols'] for p in plan['proposals']))

    def test_native_clock_restores_final_two_members_by_source_identity(self):
        output = write_case(*example())
        notes = output['native_notes']
        matching = [n for n in notes if n['source_proof'] and n['source_proof']['symbol_index'] in [160, 246]
                    and n['source_proof']['source_staff'] == 7]
        self.assertEqual(len(matching), 2)

    def test_new_directory_can_use_provided_geometry_without_old_paths(self):
        case, geometry = example()
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / 'unseen-name' / 'scan'
            target.mkdir(parents=True)
            for name in ['source.png', 'source.musicxml', 'source.reading.json', 'layout.json']:
                shutil.copyfile(case / name, target / name)
            other = Path(directory) / 'independent.json'
            shutil.copyfile(geometry, other)
            output = write_case(target, other)
        self.assertTrue(output.get('chord_flag_changes'))
        self.assertFalse(output.get('historical_geometry_or_candidate_used', True))

    def test_whole_second_attachment_is_retained_in_combined_writer(self):
        output = write_case(*example('jiewo', 1))
        self.assertTrue(any(p['member_symbol'] == 5 and p['root_symbol'] == 62 for p in output['extended_attachments']))
        measure = E.fromstring(output['candidate_xml']).find("part[@id='P2']").findall('measure')[2]
        notes = [n for n in measure.findall('note') if n.findtext('staff') == '2']
        self.assertIsNotNone(notes[1].find('chord'))

    def test_different_read_voice_is_not_forced_into_chord(self):
        case, geometry = example()
        tokens = json.loads((case / 'source.reading.json').read_text(encoding='utf-8'))['tokens']
        tokens['54']['voice']['v'] = 2
        self.assertFalse(any(54 in p['member_symbols'] for p in chord_plan(case, geometry, token_override=tokens)['proposals']))

    def test_actual_broken_common_stem_does_not_override_model(self):
        case, geometry = example()
        plan = chord_plan(case, geometry)
        selected = [p for p in plan['proposals'] if p['root_symbol'] == 82]
        self.assertEqual(len(selected), 1)
        p = selected[0]
        gray = cv2.imread(str(case / 'source.png'), 0)
        stem = p['source_cluster']['actual_common_stem']
        unit = p['unit']
        x = stem['x']
        y = (stem['free_y'] + min(b['head']['center'][1] for b in p['bodies'])) / 2
        gray[round(y - .3 * unit):round(y + .3 * unit), round(x - .4 * unit):round(x + .4 * unit)] = 255
        self.assertFalse(any(p['root_symbol'] == 82 for p in chord_plan(case, geometry, gray)['proposals']))


if __name__ == '__main__':
    unittest.main()
