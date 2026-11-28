import collections,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_temporal_notes import read
from score_mapping import align
from source_assignment import assign
from repair_octave import written_index
import cv2
manifest=json.loads((ROOT/'round53/cached-complete-mendelssohn-v2/manifest.json').read_text());rows=[]
for prev,nxt in zip(manifest['pages'],manifest['pages'][1:]):
    a=read(ET.parse(prev['candidate']).getroot());b=read(ET.parse(nxt['candidate']).getroot());last=max(n['measure']for n in a);candidates=[]
    for i,n in enumerate(a):
        if n['measure']!=last or not n['node'].findall("notations/slur[@type='start']"):continue
        for j,m in enumerate(b):
            if m['measure']==1 and m['staff']==n['staff']and m['voice']==n['voice']and m['onset']=='0'and all(m[k]==n[k]for k in ['step','alter','octave'])and m['node'].findall("notations/slur[@type='stop']"):candidates.append({'start_ordinal':i,'stop_ordinal':j,'start':{k:v for k,v in n.items()if k!='node'},'stop':{k:v for k,v in m.items()if k!='node'}})
    for side,page in [('start',prev),('stop',nxt)]:
        case=Path(page['case']);base,reject=align(ET.parse(case/'source.musicxml').getroot(),json.loads((case/'tokens.json').read_text()));assert not reject
        seg=json.loads((case/'segmentation.json').read_text());g=cv2.imread(str(case/'source.png'),0);assignments,_=assign(base,seg,[],g,2,{1:0},written_index)
        for c in candidates:
            wanted=c[side];mapping=page['xml_boundary_measure_map'];options=[i for i,n in enumerate(base)if str(mapping[str(n['measure'])])==str(wanted['measure'])and all(n[k]==wanted[k]for k in ['staff','voice','onset','duration','step','alter','octave','grace','chord'])]
            c[side+'_baseline_options']=options
            if len(options)==1:c[side+'_source_assignment']=assignments.get(options[0]);c[side+'_token']=base[options[0]]['token']
    rows.append({'pages':[prev['page'],nxt['page']],'candidates':candidates})
(ROOT/'round54/boundary-probe.json').write_text(json.dumps(rows,indent=2));print(json.dumps(rows,indent=2))
