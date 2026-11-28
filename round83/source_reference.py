"""Independent visual transcription for EVALUATION ONLY; never an inference input.

Nonblind source audit: the analyst had seen baseline output before writing this file.
Unit is a quarter note. Source is written order, not unfolded repeats.
"""
import json
from pathlib import Path

CLEAN38 = [
    'A4:1/2 G#4:1/2 A4:1/2',
    'C#5:1/2 A4:1/2 F#4:1/2',
    'A4:3/4 F#4:1/4 E#4:1/4 F#4:1/4',
    'E4:3/2',
    'E4:1/4 C#4:1/4 E4:1/4 F#4:1/4 A4:1/2',
    'F#4:1/4 G4:1/4 F#4:1/4 E4:1/4 C#4:1/2',
    'F#4:3/4 E4:1/4 C#4:1/4 B3:1/4',
    'A3:3/2',
]
CLEAN24 = [
    'Bb4:1 G4:1',
    'D5:1/2 Bb4:1/4 A4:1/4 G4:1',
    'A4:1/2 Bb4:1/2 B4:3/4 C5:1/4',
    'D5:3/2 F#4:1/2',
    'G4:1 Eb5:1',
    'D5:1/4 C5:1/2 Bb4:1/4 A4:1',
    'D4:3/2 E4:1/4 F#4:1/4',
    'G4:2',
]
PHOTO = [
    # System 1, measures 1--6.
    'G4:1/2 Eb5:1/2 D5:1/2 B4:1/2',
    'C5:1/2 Bb4:1/4 Ab4:1/4 G4:1/2 G4:1/2',
    'G4:1/2 G4:1/2 Bb4:1/2 Ab4:1/2',
    'F4:3/2 G4:1/4 Ab4:1/4',
    'Bb4:1/2 G5:1/2 F5:1/2 D5:1/2',
    'Eb5:1/2 D5:1/4 C5:1/4 B4:1/2 B4:1/2',
    # System 2, measures 7--12; first ending m8, second ending m9.
    'C5:1/2 Ab4:1/2 F#4:1/2 F#4:1/2',
    'G4:2',
    'G4:1 rest:1/2 G4:1/4 Ab4:1/4',
    'Bb4:1/2 G4:1/4 F4:1/4 Eb4:1/2 Eb4:1/2',
    'Eb4:3/2 G4:1/4 Ab4:1/4',
    'Bb4:1/2 G4:1/4 F4:1/4 Eb4:1/2 Eb4:1/2',
    # System 3, measures 13--18.
    'Eb4:3/2 G4:1/4 Ab4:1/4',
    'Bb4:1/2 G4:1/2 F4:1/2 E4:1/2',
    'F4:1/2 G4:1/2 Ab4:1/2 C5:1/2',
    'Eb5:1/2 C5:1/2 Bb4:1/2 Ab4:1/2',
    'G4:1 F4:1/2 G4:1/4 Ab4:1/4',
    'Bb4:1/2 G4:1/4 F4:1/4 Eb4:1/2 Eb4:1/2',
    # System 4, measures 19--24.
    'Eb4:3/2 G4:1/4 Ab4:1/4',
    'Bb4:1/2 G4:1/4 F4:1/4 Eb4:1/2 Eb4:1/2',
    'Eb4:3/2 D4:1/4 Eb4:1/4',
    'F4:1/2 Gb4:1/2 F4:1/2 Eb4:1/2',
    'D4:1/2 Ab4:1/2 G4:1/2 F4:1/2',
    'Eb4:1/2 C5:1/2 Bb4:1/2 Ab4:1/2',
    # System 5, measures 25--30.
    'G4:1/2 Eb5:1/2 D5:1/2 B4:1/2',
    'C5:1/2 Bb4:1/4 Ab4:1/4 G4:1/2 G4:1/2',
    'G4:1/2 G4:1/2 Bb4:1/2 Ab4:1/2',
    'F4:3/2 G4:1/4 Ab4:1/4',
    'Bb4:1/2 G5:1/2 F5:1/2 D5:1/2',
    'Eb5:1/2 D5:1/4 C5:1/4 B4:1/2 B4:1/2',
    # System 6, measures 31--36.
    'C5:1/2 Ab4:1/2 G4:1/2 G4:1/2',
    'G4:3/2 G4:1/2',
    'G4:1/2 G5:1/2 F5:1/2 D5:1/2',
    'Eb5:1/2 D5:1/4 C5:1/4 B4:1/2 C5:1/2',
    'G4:3/4 Ab4:1/4 G4:1/2 G4:1/2',
    'C4:3/2 rest:1/2',
]
REFERENCES = {
    'clean-3-8': dict(key=3, time='3/8', measures=CLEAN38,
                    accidentals={'3:3': 'sharp', '6:2': 'natural'},
                    final_barline='light-heavy'),
    'clean-2-4': dict(key=-2, time='2/4', measures=CLEAN24,
                    accidentals={'3:3': 'natural', '4:2': 'sharp',
                                 '7:2': 'natural', '7:3': 'sharp'},
                    final_barline='light-heavy'),
    'book-photo': dict(key=-3, time='2/4', measures=PHOTO,
                      accidentals={'1:4': 'natural', '6:4': 'natural',
                                   '7:3': 'sharp', '14:4': 'natural',
                                   '22:2': 'flat', '23:3': 'natural',
                                   '25:4': 'natural', '30:4': 'natural',
                                   '34:4': 'natural'},
                      repeat_backward_measure=8, repeat_forward_measure=9,
                      endings={'8': '1', '9': '2'},
                      final_barline='light-heavy'),
}

if __name__ == '__main__':
    path=Path(__file__).with_name('source-reference-v1.json')
    path.write_text(json.dumps(dict(method='Nonblind independent visual source transcription; evaluation only',
                                   references=REFERENCES), indent=2), encoding='utf-8')
    print(path)
