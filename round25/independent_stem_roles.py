"""Recover an independent bare up-stem role beside an opposite-stem head.

Conservative source-only prototype. It changes no pitch and uses no score name,
measure number, expected count, reference file, or reference rhythm.
"""
import copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
from fractions import Fraction as F
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT.parent/'optimal-omr/scripts')]
from source_backbone_values import stem,read as value
from source_clock import head_ink
from sloped_stacks import read as stack
from source_continuous_stacks import read as rails
from octave_lines import staff_lines
from score_mapping import align,read_notes
from source_assignment import assign
from repair_octave import written_index
from voice_serialization import canonicalize

def thin_gap(gray,box,staff,u):
    xa,ya,xb,yb=map(round,box)
    if xa<0 or ya<0 or xb>gray.shape[1]or yb>gray.shape[0]or xb-xa<2 or yb-ya<2:return None
    p=(gray[ya:yb,xa:xb]<140).astype(np.uint8)
    for sy in staff_lines(staff,(xa+xb)/2):
        a=max(0,round(sy-.12*u)-ya);b=min(p.shape[0],round(sy+.12*u)+1-ya)
        if b>a:p[a:b]=0
    distance=float(cv2.distanceTransform(p,cv2.DIST_L2,3).max())
    if distance>.12*u:return None
    return {'box':[xa,ya,xb,yb],'max_ink_radius':distance,'maximum_radius':.12*u}

def read(gray,head_id,segmentation,beams,staff_index):
    h=segmentation['heads'][head_id];staff=segmentation['staffs'][staff_index];u=beams['unit']
    if not head_ink(gray,{'head':h},u)['accepted']:return None
    ss=stem(gray,h,u,True)
    if ss is None or not 2.5<ss['length_spaces']<4.5:return None
    strokes=stack(gray,ss['x'],ss['free_y'],0,u)
    # Only the specific collision of one neighboring filled oval with the
    # beam sampler is considered here. Other stem/beam cases remain untouched.
    if strokes['count']!=1 or strokes['sample_side']!=-1:return None
    cx,cy=h['center'];neighbors=[]
    for i,q in enumerate(segmentation['heads']):
        if i==head_id:continue
        x,y=q['center'];w,hh=q['size']
        if abs(x-cx)>.65*u or not 1.8*u<cy-y<4*u:continue
        if not .1*u<y-ss['free_y']<1.1*u:continue
        if not head_ink(gray,{'head':q},u)['accepted']:continue
        xa,xb=x-.7*w,x+.7*w;ya,yb=y-.75*hh,y+.75*hh
        if xb>ss['x']-.13*u:continue
        stroke=strokes['strokes'][0]
        if stroke['start']<ya or stroke['end']>yb:continue
        gap=thin_gap(gray,[xb+1,stroke['start']-.1*u,ss['x']-1,stroke['end']+.1*u],staff,u)
        if gap is None:continue
        # A true opposite stem has to touch the companion head, not merely
        # cross a staff/ledger line beneath it.
        down=stem(gray,q,u,False)
        if down is None:continue
        detached=thin_gap(gray,[down['x']+2,cy-.3*u,cx-.6*h['size'][0]-1,cy+.3*u],staff,u)
        if detached is None:continue
        supported=[]
        for beam in beams['beams']:
            if not any(z['head_id']==i and z['stem_direction']=='down'and abs(z.get('stem_x',a['stem_x'])-down['x'])<.25*u for a in beam['attacks']for z in a['heads']):continue
            # Remove the false attachment of the lower head from the graph;
            # every remaining physical stem must still reach actual rails.
            sub=copy.deepcopy(beam)
            for a in sub['attacks']:
                a['heads']=[z for z in a['heads']if z['head_id']!=head_id];a['head_ids']=[z['head_id']for z in a['heads']]
            sub['attacks']=[a for a in sub['attacks']if a['heads']]
            if len(sub['attacks'])<2:continue
            proof=rails(gray,sub,u)
            if proof is not None:supported.append({'beam_id':beam['id'],'proof':proof})
        if not supported:continue
        # With a visible gap proving this oval is disconnected from the bare
        # stem, exclude only its bounded head area, then reuse the stricter
        # original quarter/flag/dot reader. No source stem is erased.
        isolated=gray.copy();isolated[max(0,round(ya)):round(yb)+1,max(0,round(xa)):round(xb)+1]=255
        quarter=value(isolated,h,staff,u,True,'quarter',0)
        if quarter is None:continue
        neighbors.append({'companion_head_id':i,'companion_stem':down,'companion_beams':supported,'source_gap_to_up_stem':gap,'source_gap_to_down_stem':detached,'excluded_companion_head_box':[xa,ya,xb,yb],'original_false_stack':strokes,'quarter_after_disconnected_oval_exclusion':quarter})
    if len(neighbors)!=1:return None
    return {'head_id':head_id,'staff_index':staff_index,'stem':ss,**neighbors[0],'actual_source_pixels':True,'reference_used':False}

def plan(image,primary,tokens,segmentation,beams,spans):
    gray=cv2.imread(str(image),0);root=ET.parse(primary).getroot();tt=json.loads(Path(tokens).read_text());notes,reject=align(root,tt)
    if reject:raise ValueError('Exact token provenance required')
    offsets={};offset=0
    for pi,p in enumerate(root.findall('part'),1):offsets[pi]=offset;offset+=int(p.findtext('measure/attributes/staves','1'))
    assigned,_=assign(notes,segmentation,spans,gray,offset,offsets,written_index);proposals=[]
    for i,n in enumerate(notes):
        a=assigned.get(i)
        if not a or a['assignment_ambiguous']or a.get('reading_order_conflict'):continue
        if n['grace']or n['chord']or n['duration']!='1/2'or n['node'].findtext('type')!='eighth':continue
        if any(n['node'].find(tag)is not None for tag in ['tie','dot','time-modification']):continue
        proof=read(gray,a['head_id'],segmentation,beams,a['staff_index'])
        if proof is None:continue
        companions=[(j,z)for j,z in enumerate(notes)if j in assigned and assigned[j]['head_id']==proof['companion_head_id']and z['part']==n['part']and z['measure']==n['measure']and z['staff']==n['staff']and z['onset']==n['onset']and not z['grace']]
        if len(companions)!=1:continue
        end=F(n['onset'])+1
        overlap=[z for z in notes if z is not n and z['part']==n['part']and z['measure']==n['measure']and z['voice']==n['voice']and F(n['onset'])<F(z['onset'])<end and not z['grace']]
        if not overlap:continue
        proposals.append({'note_ordinal':i,'token_index':n['token']['token_index'],'part':n['part'],'measure':n['measure'],'staff':n['staff'],'voice':n['voice'],'pitch':[n['step'],n['alter'],n['octave']],'onset':n['onset'],'old_duration':n['duration'],'new_duration':'1','new_type':'quarter','companion_note_ordinal':companions[0][0],'same_voice_overlapping_roles':len(overlap),'proof':proof})
    return {'proposals':proposals,'reference_used':False,'scope':'only independently proved bare up-stems with disconnected opposite-stem companion heads'}

def apply(p,candidate,output):
    root=ET.parse(candidate).getroot();nn=read_notes(root);changes=[];unapplied=[]
    for pr in p['proposals']:
        matching=[n for n in nn if n['part']==pr['part']and n['measure']==pr['measure']and n['staff']==pr['staff']and n['onset']==pr['onset']and [n['step'],n['alter'],n['octave']]==pr['pitch']and n['duration']==pr['old_duration']and not n['grace']and not n['chord']]
        if len(matching)!=1:unapplied.append({'token':pr['token_index'],'reason':'current_identity_not_unique_or_already_changed'});continue
        n=matching[0];node=n['node'];part=root.findall('part')[pr['part']-1];measure=part.findall('measure')[pr['measure']-1];children=list(measure);index=children.index(node)
        if index+1<len(children)and children[index+1].tag=='note'and children[index+1].find('chord')is not None:unapplied.append({'token':pr['token_index'],'reason':'following_chord_requires_separate_role_proof'});continue
        if any(node.find(tag)is not None for tag in ['tie','dot','time-modification']):continue
        division=1
        for m in part.findall('measure')[:pr['measure']]:
            for child in m:
                if child.tag=='attributes'and child.findtext('divisions'):division=int(child.findtext('divisions'))
                if child is node:break
        delta=(F(pr['new_duration'])-F(n['duration']))*division
        if delta.denominator!=1:raise ValueError('Duration grid cannot represent source value')
        voice=str(max([int(z['voice'])for z in nn if z['part']==pr['part']and z['voice'].isdigit()]+[0])+1)
        node.find('duration').text=str(int(F(pr['new_duration'])*division));node.find('type').text=pr['new_type'];node.find('voice').text=voice
        for tag in ['beam']:
            for z in node.findall(tag):node.remove(z)
        backup=ET.Element('backup');ET.SubElement(backup,'duration').text=str(int(delta));measure.insert(index+1,backup)
        n.update(duration=pr['new_duration'],voice=voice);changes.append({**pr,'new_voice':voice})
    output=Path(output)
    if not changes:output.write_bytes(Path(candidate).read_bytes())
    else:
        raw=output.with_suffix('.raw.musicxml');ET.ElementTree(root).write(raw,encoding='utf-8',xml_declaration=True);canonicalize(raw,output);raw.unlink()
    return {'changes':changes,'not_applied':unapplied,'reference_used':False}
