"""End-to-end omission recovery, negative source and exact XML protection."""
import argparse,copy,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cv2
R=Path(__file__).resolve().parents[1];O=R/'round70';sys.path[:0]=[str(O),str(R/'round69'),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts'),str(R/'round9')];ap=argparse.ArgumentParser();ap.add_argument('--baseline',action='store_true');ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(exist_ok=False);load=lambda p:json.loads(Path(p).read_text());row=load(R/'round68/op48-recovered-complete-v1/manifest.json')['pages'][0];case=Path(row['case']);stage=Path(row['candidate_before_complete_lane']).parent;candidate=R/'round69/op48-ledger-pages123-v3/page-01/candidate.musicxml';inputs={'image':case/'source.png','primary':case/'source.musicxml','tokens':case/'tokens.json','segmentation':stage/'augmented-segmentation.json','beam_graph':stage/'beam-graph.json','candidate':candidate};records=[]
def sequence(path):
 m=ET.parse(path).findall('part/measure')[14];return [(n.findtext('pitch/step'),int(n.findtext('pitch/alter','0')),int(n.findtext('pitch/octave')))for n in m.findall('note')if n.find('grace')is not None and n.findtext('staff')=='1']
want=[('E',-1,5),('F',0,5),('E',-1,5),('D',0,5),('E',-1,5)]
if a.baseline:assert sequence(candidate)==want,'Actual source group has5 notes;current candidate still omits its initial Eb5';raise AssertionError('Unexpected baseline pass')
from source_missing_grace_numbered import plan,apply
from run_checks import schema
from lxml import etree
def check(name,ok):
 records.append({'name':name,'passed':bool(ok)});(a.out/'progress.json').write_text(json.dumps(records,indent=2));print(records[-1],flush=True);assert ok,name
p=plan(**inputs);(a.out/'plan.json').write_text(json.dumps(p,indent=2));check('one_independent_source_missing_note',len(p['proposals'])==1 and len(p['proposals'][0]['insertions'])==1);target=a.out/'candidate.musicxml';audit=apply(p,candidate,target);schema().assertValid(etree.parse(str(target)));check('complete_five_note_grace_sequence',sequence(target)==want);check('reverse_XML_restoration_preserves_all_original_nodes',audit['exact_reverse_xml_restored']);check('no_fixed_duration_or_tuplet_inserted',all(n.find('duration')is None and n.find('time-modification')is None for n in ET.parse(target).findall('part/measure/note')if n.get('id','').startswith('source-grace-')))
again=plan(**{**inputs,'candidate':target});check('idempotent_no_duplicate_grace',not again['proposals']);second=a.out/'twice.musicxml';apply(again,target,second);check('idempotence_exact_bytes',target.read_bytes()==second.read_bytes())
q=copy.deepcopy(p);q['proposals'][0]['insertions'][0]['pitch']=['F',1,5]
try:apply(q,candidate,a.out/'forged.musicxml')
except ValueError:check('forged_pitch_rejected',not(a.out/'forged.musicxml').exists())
else:raise AssertionError('Forged pitch exported')
g=cv2.imread(str(inputs['image']),0);proof=p['proposals'][0]['source_group'];first=proof['rows'][0];x,y=first['head']['center'];w,h=first['head']['size'];im=g.copy();cv2.rectangle(im,(round(x-w/2-2),round(y-h/2-2)),(round(x+w/2+2),round(y+h/2+2)),255,-1);erased=a.out/'erased-missing-head.png';cv2.imwrite(str(erased),im);q=plan(**{**inputs,'image':erased});check('erased_missing_note_never_recreated',not q['proposals']);(a.out/'audit.json').write_text(json.dumps(audit,indent=2));(a.out/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'records':records},indent=2))
