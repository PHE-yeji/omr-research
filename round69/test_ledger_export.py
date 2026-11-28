"""Check real export, stale-source rejection, forged pitches and idempotence."""
import argparse,copy,hashlib,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
R=Path(__file__).resolve().parents[1];O=R/'round69';sys.path[:0]=[str(O),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts'),str(R/'round9')]
from source_ordinary_ledger_pitch import plan,apply
from source_temporal_notes import read
from run_checks import schema
from lxml import etree
ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(exist_ok=False);load=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();p=load(O/'op48-ledger-pages123-v3/page-01/plan.json');candidate=Path(p['candidate']);before=sha(candidate);records=[]
def check(name,ok):
 records.append({'name':name,'passed':bool(ok)});(a.out/'progress.json').write_text(json.dumps(records,indent=2));print(records[-1],flush=True);assert ok,name
target=a.out/'positive.musicxml';audit=apply(p,candidate,target);schema().assertValid(etree.parse(str(target)));before_notes=read(ET.parse(candidate).getroot());after_notes=read(ET.parse(target).getroot());changed=[i for i,(x,y)in enumerate(zip(before_notes,after_notes))if (x['step'],x['alter'],x['octave'])!=(y['step'],y['alter'],y['octave'])];check('exactly_source_proved_low_C_corrected',changed==[62]and(after_notes[62]['step'],after_notes[62]['alter'],after_notes[62]['octave'])==('C',0,1));check('note_count_order_clock_and_voices_preserved',len(before_notes)==len(after_notes)and all(all(x[k]==y[k]for k in ['part','measure','staff','voice','onset','duration','grace','chord'])for x,y in zip(before_notes,after_notes)));check('full_reverse_xml_restores_original',audit['exact_reverse_xml_restored']);check('original_bytes_unchanged',sha(candidate)==before)
def rejected(name,modified,input_path=candidate):
 out=a.out/(name+'.musicxml')
 try:apply(modified,input_path,out)
 except ValueError as e:check(name,not out.exists());return
 raise AssertionError(name+' unexpectedly exported')
q=copy.deepcopy(p);q['proposals'][0]['changes'][0]['after_pitch']=['D',0,1];rejected('forged_D1_not_from_source_rejected',q)
q=copy.deepcopy(p);q['source_inputs'][0]['sha256']='0'*64;rejected('stale_source_hash_rejected',q)
q=copy.deepcopy(p);q['candidate_sha256']='0'*64;rejected('stale_candidate_hash_rejected',q)
again=plan(**{k:Path(v)for k,v in p['inference_inputs'].items()},candidate=target);check('corrected_output_not_corrected_twice',not again['proposals']);second=a.out/'idempotent.musicxml';aa=apply(again,target,second);check('no_proposal_preserves_exact_output_bytes',target.read_bytes()==second.read_bytes()and not aa['changes']);(a.out/'audit.json').write_text(json.dumps(audit,indent=2));(a.out/'results.json').write_text(json.dumps({'all_passed':True,'passed':len(records),'records':records},indent=2))
