import copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'round54'),str(ROOT/'experimental'),str(ROOT/'rhythm'),str(ROOT/'scripts')]
from source_document_ties import temporal_pair
from source_temporal_notes import read
from source_actual_rests import events
base=json.loads((ROOT/'round54/document-tie-plan-v2.json').read_text());p=base['proposals'][0];records=[]
def setup():
    pp=[]
    for side in ['start','stop']:
        root=ET.parse(base['pages'][p[side]['page']-1]['candidate']).getroot();nn=read(root);pp.append({'root':root,'notes':nn,'rests':events(root)})
    return pp[0],pp[1],pp[0]['notes'][p['start']['page_ordinal']],pp[1]['notes'][p['stop']['page_ordinal']]
def run(name,fn,expected):
    a,b,n,m=setup();fn(a,b,n,m);passed=temporal_pair(a,b,n,m)==expected;records.append({'name':name,'passed':passed});assert passed,name
run('actual_temporally_adjacent_equal_pitch',lambda *args:None,True)
for k,v in [('voice','999'),('staff','1'),('step','F'),('alter',1),('octave',3),('onset','1/4'),('measure',2),('grace',True),('duration','0')]:run('mismatched_stop_'+k,lambda a,b,n,m,k=k,v=v:m.__setitem__(k,v),False)
run('source_ends_before_bar_boundary',lambda a,b,n,m:n.__setitem__('duration','1'),False)
run('source_extends_past_bar_boundary',lambda a,b,n,m:n.__setitem__('duration','3'),False)
run('missing_start_slur',lambda a,b,n,m:n['node'].find('notations').remove(n['node'].find('notations/slur')),False)
run('missing_stop_slur',lambda a,b,n,m:m['node'].find('notations').remove(m['node'].find('notations/slur')),False)
run('duplicate_start_slur',lambda a,b,n,m:ET.SubElement(n['node'].find('notations'),'slur',type='start'),False)
run('already_tied_endpoint',lambda a,b,n,m:ET.SubElement(n['node'],'tie',type='start'),False)
run('repeat_at_boundary',lambda a,b,n,m:ET.SubElement(ET.SubElement(a['root'].findall('part/measure')[-1],'barline'),'repeat',direction='backward'),False)
run('alternate_ending_at_boundary',lambda a,b,n,m:ET.SubElement(ET.SubElement(b['root'].findall('part/measure')[0],'barline'),'ending',number='1',type='start'),False)
run('jump_at_boundary',lambda a,b,n,m:ET.SubElement(ET.SubElement(a['root'].findall('part/measure')[-1],'direction'),'sound',dacapo='yes'),False)
run('free_measure_boundary',lambda a,b,n,m:ET.SubElement(ET.SubElement(ET.SubElement(a['root'].findall('part/measure')[-1],'attributes'),'time'),'senza-misura'),False)
run('intervening_same_voice_event',lambda a,b,n,m:a['notes'].append(dict(n,onset='7/2',duration='1/4',step='G')),False)
run('intervening_same_voice_rest',lambda a,b,n,m:a['rests'][n['measure']].append(dict(staff=n['staff'],voice=n['voice'],onset='7/2',duration='1/4',grace=False,node=ET.fromstring('<note><rest/></note>'))),False)
run('same_onset_rest_conflict',lambda a,b,n,m:b['rests'][1].append(dict(staff=m['staff'],voice=m['voice'],onset='0',duration='1/4',grace=False,node=ET.fromstring('<note><rest/></note>'))),False)
run('overlapping_previous_event',lambda a,b,n,m:a['notes'].append(dict(n,onset='3/2',duration='1',step='G')),False)
run('overlapping_next_event',lambda a,b,n,m:b['notes'].append(dict(m,onset='1/2',duration='1/4',step='G')),False)
run('grace_before_stop',lambda a,b,n,m:b['notes'].append(dict(m,grace=True,step='G')),False)
run('ambiguous_same_pitch_unison',lambda a,b,n,m:b['notes'].append(dict(m)),False)
out=ROOT/'round54/temporal-controls-v2.json';assert not out.exists();out.write_text(json.dumps({'all_passed':True,'passed':len(records),'total':len(records),'records':records},indent=2));print('passed',len(records))

