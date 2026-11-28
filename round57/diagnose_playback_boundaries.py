"""Evaluation-only locate document clock drift; never an inference input."""
import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
from collections import defaultdict
import verovio
ROOT=Path(__file__).resolve().parents[1];out={}
for label,path in [('reference',ROOT/'round47/evaluation-only-publisher.musicxml'),('candidate',ROOT/'round57/assembled-development-v2.musicxml')]:
    root=ET.parse(path).getroot();identities={}
    for mi,m in enumerate(root.findall('part/measure'),1):
        for j,n in enumerate(m.findall('note')):
            if n.find('pitch')is None:continue
            ident=f'playback-probe-{mi}-{j}';n.set('id',ident);identities[ident]={'measure':mi,'grace':n.find('grace')is not None}
    kit=verovio.toolkit();kit.setOptions({'inputFrom':'musicxml'});assert kit.loadData(ET.tostring(root,encoding='unicode'));times=kit.renderToTimemap();onsets=defaultdict(list)
    for t in times:
        for ident in t.get('on',[]):
            if ident in identities and not identities[ident]['grace']:onsets[identities[ident]['measure']].append(t.get('qstamp'))
    out[label]={'first_nongrace_onset_by_measure':{str(m):min(a)for m,a in onsets.items()},'all_nongrace_onsets_by_measure':dict(onsets),'timemap_sample':times[:3]}
out['first_pass_differences']=[{'measure':m,'reference':out['reference']['first_nongrace_onset_by_measure'][str(m)],'candidate':out['candidate']['first_nongrace_onset_by_measure'][str(m)],'delta':out['candidate']['first_nongrace_onset_by_measure'][str(m)]-out['reference']['first_nongrace_onset_by_measure'][str(m)]}for m in range(1,26)]
out.update(reference_evaluation_only=True,inference_not_modified=True,general_goal_complete=False)
(ROOT/'round57/playback-boundary-diagnosis.json').write_text(json.dumps(out,indent=2));print(json.dumps(out['first_pass_differences'],indent=2))
