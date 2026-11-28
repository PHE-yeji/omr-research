import tempfile
import unittest
from pathlib import Path
from fresh_stages import stage_commands

class FreshStageTests(unittest.TestCase):
    def test_source_read_runs_once_then_stages_consume_immediately_previous_export(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            image = base/'original.png'
            steps = stage_commands(image,base/'work')
            self.assertEqual([v for v,args in steps],[89,90,93,94,95,96,97])
            self.assertEqual(steps[0][1],['--image',str(image),'--out',str(base/'work/stage89')])
            for (previous,_),(current,args) in zip(steps,steps[1:]):
                self.assertEqual(args,['--from-page-export',str(base/f'work/stage{previous}/export'),
                                       '--out',str(base/f'work/stage{current}')])
