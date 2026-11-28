import copy
import math
import unittest

from tie_context import classify, revise_tokens


def fixture():
    def symbol(i, x, y, cls='note_eighth'):
        return dict(i=i, cls=cls, box=[x-6, y-5, x+6, y+5], staff=0, bar=0)
    syms = [symbol(0, 50, 40), symbol(1, 90, 35), symbol(2, 130, 40),
            dict(i=3, cls='curve', box=[49, 53, 131, 72], staff=0, bar=0)]
    layout = dict(width=180, height=100, syms=syms,
                  staves=[dict(sp=10, y0=20, y1=60)], systems=[])
    def token(pos, onset):
        return dict(real={'p': .999}, cls={'v': 'note_eighth', 'p': .999},
                    pos={'v': pos, 'p': .999}, voice={'v': 1, 'p': .999},
                    alter={'v': 'key', 'p': .999}, grace={'v': 'none', 'p': .999},
                    chord=0.0, tie=0.0, onset=onset, onset_p=.999)
    tokens = {'0': token(0, 0), '1': token(1, .5), '2': token(0, 1),
              '3': {'real': {'p': .999}, 'cls': {'v': 'curve', 'p': .999}}}
    tokens['0']['tie'] = .95
    def event(i, step, onset):
        return dict(si=i, kind='note', step=step, octave=4, alter=0, typ='eighth', dots=0,
                    voice=1, chord=False, grace='none', dur='1/2', onset=onset, onset_p=1.0)
    events = [event(0, 'C', 0), event(1, 'D', .5), event(2, 'C', 1)]
    pairs = [dict(start=copy.deepcopy(events[0]), stop=copy.deepcopy(events[2]), next=False)]
    gray = [[255]*180 for _ in range(100)]
    for s in syms[:3]:
        a, b, c, d = s['box']
        for y in range(b, d+1):
            for x in range(a, c+1): gray[y][x] = 0
    for x in range(50, 131):
        y = round(54 + 16*(1-((x-90)/40)**2))
        for j in range(y-1, y+2): gray[j][x] = 0
    heads = [dict(center=[50, 40]), dict(center=[90, 35]), dict(center=[130, 40])]
    return [layout, tokens, pairs, events, heads, gray]


class TieContextTests(unittest.TestCase):
    def test_source_curve_over_distinct_same_voice_attack_is_slur(self):
        args = fixture(); old = copy.deepcopy(args)
        proposals = classify(*args)
        self.assertEqual([(p['start'], p['stop'], p['interior']) for p in proposals], [(0, 2, [1])])
        self.assertEqual(args, old)

    def test_revision_changes_only_the_supported_start_tie_flag(self):
        args = fixture(); original = copy.deepcopy(args[1])
        changed, audit = revise_tokens(args[1], classify(*args))
        self.assertEqual(changed['0']['tie'], 0.0)
        restored = copy.deepcopy(changed); restored['0']['tie'] = original['0']['tie']
        self.assertEqual(restored, original)
        self.assertEqual(args[1], original)
        self.assertEqual(len(audit), 1)

    def test_true_adjacent_tie_and_other_voice_passing_note_survive(self):
        args = fixture(); args[2][0]['next'] = True
        self.assertEqual(classify(*args), [])
        args = fixture(); args[1]['1']['voice']['v'] = 2; args[3][1]['voice'] = 2
        self.assertEqual(classify(*args), [])

    def test_sustained_duration_over_intermediate_attack_is_not_shortened(self):
        args = fixture(); args[3][0]['dur'] = '3/2'; args[2][0]['start']['dur'] = '3/2'
        self.assertEqual(classify(*args), [])

    def test_chords_graces_and_multiple_voices_are_ambiguous(self):
        for index in range(3):
            for kind in ['chord', 'grace']:
                args = fixture()
                if kind == 'chord': args[1][str(index)]['chord'] = .99; args[3][index]['chord'] = True
                else: args[1][str(index)]['grace']['v'] = 'grace'; args[3][index]['grace'] = 'grace'
                self.assertEqual(classify(*args), [], (index, kind))

    def test_a_chord_member_to_the_left_of_start_prevents_reinterpreting_its_tie(self):
        args = fixture(); symbol = copy.deepcopy(args[0]['syms'][0])
        symbol.update(i=4, box=[38, 43, 50, 53]); args[0]['syms'].append(symbol)
        token = copy.deepcopy(args[1]['0']); token.update(chord=.999, tie=0.0); args[1]['4'] = token
        event = copy.deepcopy(args[3][0]); event.update(si=4, chord=True, step='G')
        args[3].append(event)
        self.assertEqual(classify(*args), [])

    def test_cross_bar_cross_staff_and_duplicate_owning_events_are_not_revised(self):
        for field in ['bar', 'staff']:
            args = fixture(); args[0]['syms'][2][field] = 1
            self.assertEqual(classify(*args), [])
        args = fixture(); args[3].append(copy.deepcopy(args[3][1]))
        self.assertEqual(classify(*args), [])

    def test_every_head_requires_unique_geometry_and_actual_pixels(self):
        for index in range(3):
            args = fixture(); args[4].pop(index)
            self.assertEqual(classify(*args), [])
            args = fixture(); s=args[0]['syms'][index]; a,b,c,d=s['box']
            for y in range(b-1, d+2):
                for x in range(a-1, c+2): args[5][y][x] = 255
            self.assertEqual(classify(*args), [])
        args = fixture(); args[4].append(copy.deepcopy(args[4][1]))
        self.assertEqual(classify(*args), [])

    def test_curve_must_be_drawn_and_arched_rather_than_a_line(self):
        for kind in ['empty', 'straight']:
            args = fixture()
            for y in range(50, 80):
                for x in range(45, 140): args[5][y][x] = 255
            if kind == 'straight':
                for x in range(50, 131): args[5][62][x] = 0
            self.assertEqual(classify(*args), [])

    def test_missing_or_ambiguous_curve_is_not_chosen(self):
        args = fixture(); args[1]['3']['real']['p'] = .4
        self.assertEqual(classify(*args), [])
        args = fixture(); extra = copy.deepcopy(args[0]['syms'][3]); extra['i'] = 4
        args[0]['syms'].append(extra); args[1]['4'] = copy.deepcopy(args[1]['3'])
        self.assertEqual(classify(*args), [])

    def test_intervening_rest_cannot_be_replaced_with_slur_logic(self):
        args = fixture(); args[0]['syms'][1]['cls'] = 'rest_eighth'; args[1]['1']['cls']['v'] = 'rest_eighth'
        self.assertEqual(classify(*args), [])

    def test_disconnected_curve_pixels_do_not_support_a_span(self):
        args = fixture()
        for y in range(50, 80):
            for x in range(76, 105): args[5][y][x] = 255
        self.assertEqual(classify(*args), [])

    def test_uncertain_voice_position_real_or_onset_does_not_delete_tie(self):
        for field in ['voice', 'pos', 'real', 'cls']:
            args = fixture(); args[1]['1'][field]['p'] = .5
            self.assertEqual(classify(*args), [], field)
        args = fixture(); args[1]['1']['onset_p'] = .4
        self.assertEqual(classify(*args), [])

    def test_source_position_and_pitch_order_are_checked(self):
        args = fixture(); args[1]['1']['pos']['v'] = 5
        self.assertEqual(classify(*args), [])
        args = fixture(); args[3][1]['step'] = 'C'; args[3][1]['octave'] = 4
        self.assertEqual(classify(*args), [])

    def test_tie_cannot_hide_a_preexisting_endpoint_accidental_conflict(self):
        args = fixture(); args[2][0]['stop']['alter'] = 1
        # The owning tie application has already copied start's alter onto the
        # decoded stop event. The pre-application pair must still be checked.
        self.assertEqual(classify(*args), [])


if __name__ == '__main__':
    unittest.main()
