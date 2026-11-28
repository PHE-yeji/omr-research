"""Probe generic measured-number plan without modifying the public pipeline."""
import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round17'),str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT.parent/'optimal-omr/scripts')]
from measured_tuplets_v2 import plan
from score_mapping import align
from source_assignment import assign
from repair_octave import written_index
from xml_events import analyze
from octave_spans import detect
folder=ROOT/'round16/op27-full-entry-final';case=folder/'baseline/page-05';s=json.loads((folder/'page-05/augmented-segmentation.json').read_text());b=json.loads((folder/'page-05/beam-graph.json').read_text());g=json.loads((folder/'page-05/source-events.json').read_text())
notes,reject=align(ET.parse(case/'source.musicxml').getroot(),json.loads((case/'tokens.json').read_text()));assert not reject
gray=cv2.imread(str(case/'source.png'),0);spans=detect(case/'source.png',s,2);aa,_=assign(notes,s,spans,gray,2,{1:0},written_index);byhead={a['head_id']:(notes[i],a)for i,a in aa.items()}
stats,events=analyze(case/'source.musicxml');r=plan(case/'source.png',b,notes,byhead,stats,events,g['attacks'])
from parallel_source_tuplets import plan as parallel_plan
from tuplet_numbers import detect as number_detect
parallel=parallel_plan(case/'source.png',b,notes,byhead,stats,events,g['attacks'],number_detect(case/'source.png',b))
(ROOT/'round17/op27-parallel-plan.json').write_text(json.dumps(parallel,indent=2));print(json.dumps([{'measure':p['measure'],'actual':p['actual_notes'],'normal':p['normal_notes'],'duration':p['quarter_duration'],'companion':p['companion_source_beam_ids']}for p in parallel['proposals']],indent=2));print(json.dumps(parallel['review']))
