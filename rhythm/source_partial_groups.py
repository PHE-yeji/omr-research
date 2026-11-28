"""Apply actually numbered subgroups before accepting a free-time guess."""
import json,xml.etree.ElementTree as ET
from pathlib import Path
import cv2
from score_mapping import align
from source_assignment import assign
from repair_octave import written_index
from xml_events import analyze
from partial_group_plan import plan as source_plan
from partial_group_export import apply as export_groups

def plan(image,primary,tokens,segmentation,beams,graph,exclude_measures=()):
    notes,rejections=align(ET.parse(primary).getroot(),json.loads(Path(tokens).read_text()))
    if rejections:raise ValueError('Exact source note identities required for partial source groups')
    gray=cv2.imread(str(image),0);assignments,_=assign(notes,segmentation,graph['octave_spans'],gray,2,{1:0},written_index)
    byhead={a['head_id']:(notes[i],a)for i,a in assignments.items()}
    stats,events=analyze(primary)
    excluded=set(map(int,graph.get('measured_tuplet_measures',{})))|set(exclude_measures)
    attacks=[a for a in graph['attacks']if a['measure']not in excluded]
    if not attacks:return {'proposals':[],'review':[],'reference_used':False}
    return source_plan(image,beams,notes,byhead,stats,events,attacks,segmentation)

def apply(plan,graph,candidate,output):
    if not plan['proposals']:
        if Path(candidate)!=Path(output):Path(output).write_bytes(Path(candidate).read_bytes())
        return {'changed_measures':[],'untargeted_events_preserved':True,'reference_used':False}
    return export_groups(graph,plan['proposals'],candidate,output)
