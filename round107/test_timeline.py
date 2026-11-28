import copy
from fractions import Fraction as F
import unittest
from xml.etree import ElementTree as E

from timeline import rewrite,read_measure


def fixture(divisions=12):
    root=E.fromstring('<score-partwise version="4.0"><part id="P1"><measure number="1"><attributes><divisions>12</divisions><time><beats>4</beats><beat-type>4</beat-type></time></attributes></measure></part></score-partwise>')
    m=root.find('part/measure')
    def note(ident,step,octave,duration,chord=False,voice='1'):
        n=E.SubElement(m,'note',id=ident)
        if chord:E.SubElement(n,'chord')
        p=E.SubElement(n,'pitch');E.SubElement(p,'step').text=step;E.SubElement(p,'octave').text=str(octave)
        E.SubElement(n,'duration').text=str(int(F(duration)*12));E.SubElement(n,'voice').text=voice
        E.SubElement(n,'type').text='16th'if F(duration)==F(1,4)else'eighth'
        E.SubElement(n,'staff').text='1';E.SubElement(n,'beam',number='1').text='continue'
        return n
    note('prefix','G',3,'1/2')
    note('a','C',4,'1/4');note('am','E',4,'1/4',True)
    back=E.SubElement(m,'backup');E.SubElement(back,'duration').text='3'
    note('b','D',4,'1/4');note('bm','F',4,'1/4',True)
    note('c','E',4,'1/4');note('cm','G',4,'1/4',True)
    note('after','F',4,'1/2')
    lyric=E.SubElement(m.find("note[@id='b']"),'lyric');E.SubElement(lyric,'text').text='字'
    if divisions!=12:
        for n in root.findall('.//duration'):n.text=str(int(F(n.text)*divisions/12))
        root.find('.//divisions').text=str(divisions)
    plan=dict(part=1,measure=1,start='1/2',written_duration='1/4',attacks=[[1,2],[3,4],[5,6]])
    return E.tostring(root),plan


class TimelineTests(unittest.TestCase):
    def test_three_chords_have_one_sixth_durations_and_distinct_onsets(self):
        source,plan=fixture();new,audit=rewrite(source,[plan]);m=E.fromstring(new).find('part/measure')
        notes=read_measure(m,F(12))['notes']
        self.assertEqual([(n['onset'],n['duration'])for n in notes],
            [('0','1/2'),('1/2','1/6'),('1/2','1/6'),('2/3','1/6'),('2/3','1/6'),
             ('5/6','1/6'),('5/6','1/6'),('1','1/2')])
        self.assertEqual(m.findtext("note[@id='b']/lyric/text"),'字')
        self.assertEqual(len(m.findall('note')),8)
        self.assertEqual(len(m.findall('note/notations/tuplet')),2)
        self.assertEqual(len(m.findall('note/time-modification')),6)
        self.assertEqual(len(audit['changed_notes']),6)

    def test_empty_or_already_correct_revision_keeps_original_bytes(self):
        source,plan=fixture();self.assertEqual(rewrite(source,[])[0],source)
        new,_=rewrite(source,[plan]);self.assertEqual(rewrite(new,[plan])[0],new)

    def test_division_grid_is_enlarged_without_changing_unselected_events(self):
        source,plan=fixture(4);new,_=rewrite(source,[plan]);root=E.fromstring(new)
        self.assertEqual(root.findtext('.//divisions'),'12')
        notes=read_measure(root.find('part/measure'),F(12))['notes']
        self.assertEqual((notes[0]['onset'],notes[0]['duration']),('0','1/2'))
        self.assertEqual((notes[-1]['onset'],notes[-1]['duration']),('1','1/2'))

    def test_partial_chord_or_multiple_owners_are_rejected(self):
        for attacks in [[[1],[3,4],[5,6]],[[1,2],[3,4],[3,4]]]:
            source,plan=fixture();plan['attacks']=attacks
            with self.assertRaises(ValueError):rewrite(source,[plan])

    def test_other_voice_and_non_rhythm_note_fields_are_preserved(self):
        source,plan=fixture();root=E.fromstring(source);m=root.find('part/measure')
        backup=E.SubElement(m,'backup');E.SubElement(backup,'duration').text='18'
        n=E.SubElement(m,'note',id='voice2');E.SubElement(n,'rest');E.SubElement(n,'duration').text='48'
        E.SubElement(n,'voice').text='2';E.SubElement(n,'type').text='whole'
        original=copy.deepcopy(root)
        new,_=rewrite(E.tostring(root),[plan]);found=E.fromstring(new)
        self.assertEqual(E.tostring(original.find(".//note[@id='voice2']")),E.tostring(found.find(".//note[@id='voice2']")))
        self.assertEqual(read_measure(found.find('part/measure'),F(12))['notes'][-1]['onset'],'0')
        for before,after in zip(original.findall('.//note'),found.findall('.//note')):
            self.assertEqual(before.findtext('pitch/step'),after.findtext('pitch/step'))
            self.assertEqual(before.findtext('pitch/octave'),after.findtext('pitch/octave'))
            self.assertEqual(before.findtext('lyric/text'),after.findtext('lyric/text'))

    def test_decimal_direction_offset_survives_a_new_integer_division_grid(self):
        source,plan=fixture(4);root=E.fromstring(source);m=root.find('part/measure')
        d=E.Element('direction');dt=E.SubElement(d,'direction-type');E.SubElement(dt,'words').text='tempo'
        E.SubElement(d,'offset').text='0.5';m.insert(1,d)
        new,_=rewrite(E.tostring(root),[plan]);after=E.fromstring(new)
        division=F(after.findtext('.//divisions'));offset=F(after.findtext('.//direction/offset'))
        self.assertEqual(offset/division,F(1,8))
        self.assertEqual(division.denominator,1);self.assertEqual(offset.denominator,1)

    def test_nested_or_separately_numbered_tuplet_is_not_erased(self):
        source,plan=fixture();root=E.fromstring(source);n=root.find(".//note[@id='a']")
        tm=E.SubElement(n,'time-modification');E.SubElement(tm,'actual-notes').text='3';E.SubElement(tm,'normal-notes').text='2'
        E.SubElement(E.SubElement(n,'notations'),'tuplet',type='start',number='2')
        with self.assertRaises(ValueError):rewrite(E.tostring(root),[plan])


if __name__=='__main__':unittest.main()
