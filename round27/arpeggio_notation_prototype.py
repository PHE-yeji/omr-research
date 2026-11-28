"""Source-backed arpeggio notation prototype; no timing/pitch modifications."""
import collections,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round27'),str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT.parent/'optimal-omr/scripts')]
from source_arpeggio_probe_reader import read as wave
from source_backbone_values import stem
from source_clock import head_ink
from score_mapping import align,read_notes
from source_assignment import assign
from repair_octave import written_index
from normalize_musicxml import normalize
def plan(image,primary,tokens,segmentation,beams,spans):
    gray=cv2.imread(str(image),0);root=ET.parse(primary).getroot();nn,reject=align(root,json.loads(Path(tokens).read_text()))
    if reject:raise ValueError('Exact source provenance required')
    offsets={};off=0
    for pi,p in enumerate(root.findall('part'),1):offsets[pi]=off;off+=int(p.findtext('measure/attributes/staves','1'))
    aa,_=assign(nn,segmentation,spans,gray,off,offsets,written_index);groups=collections.defaultdict(list);u=beams['unit']
    for i,n in enumerate(nn):
        if not n['grace']:groups[n['part'],n['measure'],n['staff'],n['voice'],n['onset']].append((i,n))
    proposals=[]
    for key,rows in groups.items():
        if len(rows)<3 or not all(i in aa and not aa[i]['assignment_ambiguous']and not aa[i].get('reading_order_conflict')for i,n in rows):continue
        if len({aa[i]['staff_index']for i,n in rows})!=1:continue
        if sum(n['chord']for i,n in rows)!=len(rows)-1 or len({n['duration']for i,n in rows})!=1:continue
        heads=[aa[i]['head']for i,n in rows];si=aa[rows[0][0]]['staff_index']
        if not all(head_ink(gray,{'head':h},u)['accepted']for h in heads):continue
        stems=[]
        for up in [True,False]:
            ss=[stem(gray,h,u,up)for h in heads]
            if any(s is None for s in ss):continue
            if max(s['x']for s in ss)-min(s['x']for s in ss)>.25*u or max(s['free_y']for s in ss)-min(s['free_y']for s in ss)>.25*u:continue
            stems.append({'direction':'up'if up else'down','actual_shared_stems':ss})
        if len(stems)!=1:continue
        proof=wave(gray,heads,segmentation['staffs'][si],u)
        if proof is None:continue
        proposals.append({'part':key[0],'measure':key[1],'staff':key[2],'voice':key[3],'onset':key[4],'head_ids':[aa[i]['head_id']for i,n in rows],'pitches':[[n['step'],n['alter'],n['octave']]for i,n in rows],'duration':rows[0][1]['duration'],'source_stems':stems[0],'actual_wavy_line':proof,'reference_used':False,'fixed_arpeggio_delay_claimed':False})
    return {'proposals':proposals,'reference_used':False,'notation_only_no_delays':True}
def apply(p,candidate,output):
    root=ET.parse(candidate).getroot();nn=read_notes(root);changes=[];not_applied=[]
    for pr in p['proposals']:
        rows=[n for n in nn if(n['part'],n['measure'],n['staff'],n['voice'],n['onset'],n['duration'])==(pr['part'],pr['measure'],pr['staff'],pr['voice'],pr['onset'],pr['duration'])]
        if collections.Counter(tuple(v)for v in pr['pitches'])!=collections.Counter((n['step'],n['alter'],n['octave'])for n in rows):not_applied.append({'measure':pr['measure'],'reason':'candidate_chord_identity_changed'});continue
        changed=0
        for n in rows:
            node=n['node'];ns=node.find('notations')
            if ns is None:ns=ET.SubElement(node,'notations')
            if ns.find('arpeggiate')is None:ET.SubElement(ns,'arpeggiate');changed+=1
        if changed:changes.append({'measure':pr['measure'],'staff':pr['staff'],'members_annotated':changed,'no_numeric_delay_written':True})
    if changes:ET.ElementTree(root).write(output,encoding='utf-8',xml_declaration=True);normalize(output,output)
    else:Path(output).write_bytes(Path(candidate).read_bytes())
    return {'changes':changes,'not_applied':not_applied,'reference_used':False}
if __name__=='__main__':
    C=ROOT/'round20/first-inference/baseline/page-04';CACHE=ROOT/'round20/first-inference/page-04';OUT=ROOT/'round27/arpeggio-prototype';OUT.mkdir(exist_ok=True);s=json.loads((CACHE/'augmented-segmentation.json').read_text());b=json.loads((CACHE/'beam-graph.json').read_text());sp=json.loads((CACHE/'source-events.json').read_text())['octave_spans'];p=plan(C/'source.png',C/'source.musicxml',C/'tokens.json',s,b,sp);(OUT/'plan.json').write_text(json.dumps(p,indent=2));a=apply(p,ROOT/'round27/clock-v1/candidate.musicxml',OUT/'candidate.musicxml');(OUT/'audit.json').write_text(json.dumps(a,indent=2));print(json.dumps({'proposals':[r['measure']for r in p['proposals']],'audit':a},indent=2))
