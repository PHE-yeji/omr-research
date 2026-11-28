"""Source inventory for unnumbered small-note groups over a measured bass.

Any grace encoding is explicitly an editorial representation of unconstrained
ornament time. We never infer a fixed tuplet ratio from the author's source or
the desired number of notes. Note-head/stem/rail evidence remains mandatory.
"""
import collections,copy,json,sys,xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round19'),str(ROOT/'rhythm'),str(ROOT/'scripts'),str(ROOT.parent/'optimal-omr/scripts')]
from score_mapping import align
from source_assignment import assign
from repair_octave import written_index
from source_cadenza import key_alter
from held_source_note import read as held_read
from parallel_source_tuplets import beam_evidence
from cue_beam_evidence import read as cue_evidence
from fingering_rows import read as fingering_row
from tuplet_digits import detect as digit_detect
from xml_events import analyze

def plan(image,primary,tokens,segmentation,beams,graph):
    gray=cv2.imread(str(image),0);root=ET.parse(primary).getroot();tt=json.loads(Path(tokens).read_text());notes,reject=align(root,tt)
    if reject:raise ValueError('Unverified source note identity')
    stats,events=analyze(primary);u=beams['unit'];aa,_=assign(notes,segmentation,graph['octave_spans'],gray,2,{1:0},written_index)
    assigned={a['head_id']:(notes[i],a)for i,a in aa.items()};decoded={h['head_id']:(a,h)for a in graph['attacks']for h in a['heads']};index={b['id']:b for b in beams['beams']}
    digits=digit_detect(image,beams);proposals=[];review=[]
    for mi in graph['targets']:
        if mi in set(map(int,graph.get('measured_tuplet_measures',{}))):continue
        attacks=[a for a in graph['attacks']if a['measure']==mi]
        if not attacks or len({a['system_index']for a in attacks})!=1 or any(len(a['heads'])!=1 for a in attacks):continue
        times=[t for t in stats['time_changes']if t['measure_index']<=mi and t['beats']and t['beat_type']]
        if not times:continue
        meter=Fraction(int(times[-1]['beats'])*4,int(times[-1]['beat_type']));used={h['head_id']for a in attacks for h in a['heads']};system=attacks[0]['system_index']
        keys=[];fifths=0
        for previous in root.findall('part/measure')[:mi]:
            for k in previous.findall('attributes/key/fifths'):fifths=int(k.text)
        for ornate,ordinary in [('1','2'),('2','1')]:
            melody=sorted([a for a in attacks if a['staff']==ornate],key=lambda a:a['x']);bass=sorted([a for a in attacks if a['staff']==ordinary],key=lambda a:a['x'])
            if not melody or not bass or any(a.get('cross_staff_beam')for a in melody+bass):continue
            if any(e['rest']for e in events if e['measure_index']==mi):continue
            levels={a['physical_beam_count']for a in bass}
            if len(levels)!=1:continue
            level=next(iter(levels));value=Fraction(1,2**level)
            if len(bass)*value!=meter:continue
            bbids=sorted({a['beam_id']for a in bass},key=lambda bid:index[bid]['x_start']);mbids=sorted({a['beam_id']for a in melody},key=lambda bid:index[bid]['x_start'])
            if len(mbids)<2:continue
            proof={bid:beam_evidence(gray,index[bid],decoded,u)for bid in bbids}
            proof.update({bid:cue_evidence(gray,index[bid],decoded,segmentation,u)for bid in mbids})
            if any(v is None for v in proof.values()):continue
            # Any actual accepted numeral beside an ornament rail is a
            # semantic conflict. It must go through measured reconstruction.
            fingerings={bid:fingering_row(gray,index[bid],u)for bid in mbids}
            conflicts=[]
            for d in digits:
                if d['beam_id']not in mbids or not d['classification']['accepted']:continue
                row=fingerings[d['beam_id']];x,y,w,h=d['box']
                belongs=row['accepted_fingering_row']and any(abs(v['box'][0]-x)<.2*u and abs(v['box'][1]-y)<.2*u for v in row['digits'])
                if not belongs:conflicts.append(d)
            if conflicts:
                review.append({'measure':mi,'reason':'nearby_digit_must_be_disambiguated_before_unmeasured_encoding'});continue
            prefix=[e for e in graph['extra_events']if e['kind']=='preserved_note'and e['token']['measure']==mi and e['token']['staff']==ornate and e.get('source_onset')=='0'and not e.get('grace')]
            if not prefix or any(e['token']['image_coordinates'][0]>=melody[0]['x']for e in prefix):continue
            prefix_nodes=[ET.fromstring(e['node_xml'])for e in prefix]
            if any(n.findtext('type')!='quarter'or len(n.findall('dot'))!=1 for n in prefix_nodes):continue
            duration=Fraction(3,2);principals=[{'kind':'opening_chord','x':float(np.mean([e['token']['image_coordinates'][0]for e in prefix])),'duration':str(duration),'events':prefix,'source_geometry_certification':'baseline_chord_context_retained_not_fully_independent'}]
            # Look for real, separately dotted held notes inside the run.
            for hi,(n,a)in assigned.items():
                if n['measure']!=mi or n['staff']!=ornate or hi in used or a['staff_index']//2!=system:continue
                h=segmentation['heads'][hi]
                if h['center'][0]<=melody[0]['x']:continue
                held=held_read(gray,h,segmentation['staffs'][a['staff_index']],n['clef'],graph['octave_spans'],a['staff_index'],u)
                if held is None:continue
                # Strong isolated source sign takes precedence; otherwise
                # no confident accidentals are invented on the held head.
                from accidental_shapes import candidates
                cc=candidates(gray,h['center'],u)
                strong=[c for c in cc if c['classification']['distance']<.6 and c['classification']['margin']>.6]
                if len(strong)>1:continue
                alter={'flat':-1,'natural':0,'sharp':1,'double_sharp':2,'double_flat':-2}[strong[0]['classification']['kind']]if strong else key_alter(held['step'],fifths)
                principals.append({'kind':'held_note','x':h['center'][0],'duration':held['written_quarter_duration'],'head_id':hi,'source_token_index':n['token']['token_index'],'head':{**held,'alter':alter},'source_geometry_certification':'actual_dotted_stem_head_octave_and_staff'})
            principals.sort(key=lambda p:p['x'])
            if len(principals)!=len(mbids)or sum(Fraction(p['duration'])for p in principals)!=meter:continue
            # Each held principal must align to the ordinary bass at the
            # onset implied by its printed value. This limits the skeleton;
            # it does not assign durations inside the small-note groups.
            cursor=Fraction(0);valid=True;groups=[]
            normal_area=float(np.median([np.prod(segmentation['heads'][a['heads'][0]['head_id']]['size'])for a in bass]))
            for i,p in enumerate(principals):
                bass_index=cursor/value
                if bass_index.denominator!=1 or int(bass_index)>=len(bass):valid=False;break
                align_x=bass[int(bass_index)]['heads'][0]['center'][0]
                if abs(align_x-p['x'])>1.5*u:valid=False;break
                p['onset']=str(cursor);cursor+=Fraction(p['duration']);end_x=principals[i+1]['x']if i+1<len(principals)else max(a['x']for a in bass+melody)+u
                bids=[bid for bid in mbids if p['x']<min(a['x']for a in melody if a['beam_id']==bid) and max(a['x']for a in melody if a['beam_id']==bid)<end_x]
                if len(bids)!=1:valid=False;break
                group=sorted([a for a in melody if a['beam_id']==bids[0]],key=lambda a:a['x'])
                areas=[float(np.prod(segmentation['heads'][a['heads'][0]['head_id']]['size']))for a in group]
                if len(group)<4 or any(area>.8*normal_area for area in areas):valid=False;break
                groups.append({'beam_id':bids[0],'head_ids':[a['heads'][0]['head_id']for a in group],'heads':[a['heads'][0]for a in group],
                   'after_principal_index':i,'nominal_before_time':str(cursor),'duration_seconds':None,'fixed_tuplet_ratio':None,
                   'actual_area_ratio_to_bass':[v/normal_area for v in areas],'encoding_policy':'editorial_small_grace_group_no_fixed_steal_time'})
            if not valid or set(g['beam_id']for g in groups)!=set(mbids):continue
            proposals.append({'measure':mi,'ornament_staff':ornate,'ordinary_staff':ordinary,'meter_quarters':str(meter),'principals':principals,'groups':groups,
                'companion':[{'head':a['heads'][0],'onset':str(j*value),'duration':str(value),'type':a['type'],'beam_id':a['beam_id'],'stem_direction':a['stem_direction']}for j,a in enumerate(bass)],
                'actual_beams':proof,'actual_fingering_rows':fingerings,'no_fixed_ornament_ratio_claimed':True,'editorial_grace_encoding_not_literal_source_grace_classification':True,
                'reference_used':False,'automatic_publication_approved':False})
    return {'proposals':proposals,'review':review,'reference_used':False}

if __name__=='__main__':
    folder=ROOT/'round18/op27-full-entry';c=folder/'baseline/page-05';g=json.loads((ROOT/'round19/geometry-v1/source-events.json').read_text());s=json.loads((ROOT/'round19/mask-cores-v1/segmentation.json').read_text());b=json.loads((ROOT/'round19/geometry-v1/beam-graph.json').read_text());r=plan(c/'source.png',c/'source.musicxml',c/'tokens.json',s,b,g)
    (ROOT/'round19/ornament-plan-v1.json').write_text(json.dumps(r,indent=2));print(json.dumps({'proposals':[{'measure':p['measure'],'principals':len(p['principals']),'groups':[len(g['heads'])for g in p['groups']],'companion':len(p['companion'])}for p in r['proposals']],'review':r['review']},indent=2))
