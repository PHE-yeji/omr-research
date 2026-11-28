import tempfile
import unittest
from pathlib import Path

from scale_workflow import trial_size,stage_commands

class AlternateScaleWorkflowTests(unittest.TestCase):
    def test_scales_native_staff_resolution_without_forcing_every_image_to3072(self):
        self.assertEqual(trial_size(2080,1.5),3136)
        self.assertEqual(trial_size(2080,96/65),3072)
        self.assertEqual(trial_size(960,1.5),1440)
        self.assertEqual(trial_size(3072,1.5),4096)

    def test_rejects_nonexperimental_or_unbounded_scale_factors(self):
        for factor in [0,1,2.1,float('nan'),float('inf')]:
            with self.assertRaises(ValueError):trial_size(2080,factor)

    def test_new_image_uses_fresh_geometry_and_ocr_then_all_current_stages(self):
        with tempfile.TemporaryDirectory() as directory:
            out=Path(directory);steps=stage_commands(Path('input.png'),out,1.5)
        self.assertEqual([name for name,args in steps],['native','alternate','geometry',89,90,93,94,95,96,97,98,99,101])
        self.assertEqual(steps[1][1],['--native-case',str(out/'native-first-prediction'),
            '--factor','1.5','--out',str(out/'alternate-first-prediction')])
        arguments=steps[3][1]
        self.assertEqual(arguments,['--case',str(out/'alternate-first-prediction'),
            '--geometry-dir',str(out/'independent-geometry'),'--out',str(out/'stage89')])
        self.assertNotIn('--rows',arguments)
        self.assertEqual(steps[-2][1][:2],['--from-page-export',str(out/'stage98/export/score')])
        self.assertEqual(steps[-1][1][:2],['--from-page-export',str(out/'stage99/export')])

if __name__=='__main__':unittest.main()
