"""Report strict results even when actual MIDI events cannot be fully paired.

No orphan event is discarded to manufacture a comparison score. Raw MIDI and
every pairing anomaly are retained; accuracy is unavailable in that case.
"""
import argparse,base64,collections,hashlib,io,json,sys
from fractions import Fraction
from pathlib import Path
import mido,verovio
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'round34'),str(R/'experimental'),str(R/'rhythm'),str(R/'scripts'),str(R/'round9')]
from evaluation_helpers import compare
from run_checks import schema
from lxml import etree
ap=argparse.ArgumentParser();ap.add_argument('--reference',type=Path,required=True);ap.add_argument('--candidate',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();assert not a.out.exists();sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();before={str(p):sha(p)for p in [a.reference,a.candidate]};schema().assertValid(etree.parse(str(a.candidate)));result=compare(a.reference,a.candidate)
def midi_audit(path,label):
 kit=verovio.toolkit();kit.setOptions({'inputFrom':'musicxml'});assert kit.loadData(path.read_text(encoding='utf8'));raw=base64.b64decode(kit.renderToMIDI());target=a.out.with_suffix('.'+label+'.mid');target.write_bytes(raw);m=mido.MidiFile(file=io.BytesIO(raw));active=collections.defaultdict(list);events=[];orphans=[];tick=0;ons=offs=0
 for ordinal,msg in enumerate(mido.merge_tracks(m.tracks)):
  tick+=msg.time
  if msg.type=='note_on'and msg.velocity>0:active[msg.channel,msg.note].append(tick);ons+=1
  elif msg.type=='note_off'or msg.type=='note_on'and msg.velocity==0:
   offs+=1;q=active[msg.channel,msg.note]
   if not q:orphans.append({'merged_event_ordinal':ordinal,'tick':tick,'quarter_position':str(Fraction(tick,m.ticks_per_beat)),'channel':msg.channel,'midi_pitch':msg.note,'message':str(msg)})
   else:
    start=q.pop(0);events.append((msg.note,Fraction(start,m.ticks_per_beat),Fraction(tick-start,m.ticks_per_beat)))
 opens=[{'channel':ch,'midi_pitch':p,'onset_ticks':ticks}for(ch,p),ticks in active.items()if ticks];audit={'all_events_paired':not orphans and not opens,'note_on_messages':ons,'note_off_messages':offs,'orphan_note_offs':orphans,'open_note_ons':opens,'raw_midi':str(target.resolve()),'raw_midi_sha256':sha(target),'fully_paired_event_count':len(events),'paired_count_is_not_accuracy_when_anomalies_exist':True,'events_not_sanitized':True,'importer':kit.getVersion()};return collections.Counter(events),audit
aa,ra=midi_audit(a.reference,'reference');bb,ca=midi_audit(a.candidate,'candidate');valid=ra['all_events_paired']and ca['all_events_paired'];actual={'status':'paired'if valid else'event_pairing_failed','expected':sum(aa.values())if ra['all_events_paired']else None,'observed':sum(bb.values())if ca['all_events_paired']else None,'matches':sum((aa&bb).values())if valid else None,'full_equal':bool(valid and aa==bb),'reference_audit':ra,'candidate_audit':ca,'no_numeric_accuracy_claim_on_unpairable_events':not valid};result.update(actual_midi=actual,candidate=str(a.candidate.resolve()),candidate_sha256=sha(a.candidate),reference=str(a.reference.resolve()),reference_sha256=sha(a.reference),all_input_score_bytes_unchanged=before=={str(p):sha(p)for p in [a.reference,a.candidate]},general_goal_complete=False);assert result['all_input_score_bytes_unchanged'];a.out.write_text(json.dumps(result,indent=2));print(json.dumps({'strict':result['strict'],'actual_midi':{k:actual[k]for k in ['status','expected','observed','matches','full_equal']},'reference_orphan_note_offs':len(ra['orphan_note_offs']),'candidate_orphan_note_offs':len(ca['orphan_note_offs'])},indent=2))
