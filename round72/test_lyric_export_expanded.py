"""Source and export controls for Chinese verse association."""
import argparse
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ap = argparse.ArgumentParser()
ap.add_argument('--legacy',action='store_true')
ap.add_argument('--out',type=Path,required=True)
a = ap.parse_args()
a.out.mkdir(exist_ok=False)
source = ROOT/'round72/normalized-first-v1/taohua/page-01/candidate.musicxml'
if a.legacy:
    root = ET.parse(source).getroot()
    tests = [{'name':'both_verses_attached_to_same_first_sung_note',
              'passed':any({l.findtext('text') for l in n.findall('lyric')} >= {'正','四'} for n in root.iter('note'))}]
else:
    from source_lyric_export import plan,apply,assign_characters
    case = ROOT/'round72/homr-first-v1/taohua/page-01'
    rows = ROOT/'round72/lyric-rows-v4/taohua/page-01/rows.json'
    p = plan(case,source,rows)
    target = a.out/'candidate.musicxml'
    audit = apply(p,source,target)
    root = ET.parse(target).getroot()
    tests = [{'name':'both_verses_attached_to_same_first_sung_note',
              'passed':any({l.findtext('text') for l in n.findall('lyric')} >= {'正','四'} for n in root.iter('note'))},
             {'name':'all_existing_musical_events_unchanged','passed':audit['all_existing_events_unchanged']},
             {'name':'reverse_delete_lyrics_restores_original_tree','passed':audit['reverse_restoration_exact']},
             {'name':'schema_valid','passed':audit['schema_valid']}]
    # Two equally located source attacks cannot own one syllable uniquely.
    chars=[{'text':'啊','confidence':1.0,'x':100.0}]
    anchors=[{'ordinal':0,'x':100.0},{'ordinal':1,'x':100.0}]
    assigned,rejected=assign_characters(chars,anchors,20.0)
    tests.append({'name':'ambiguous_source_attack_not_assigned','passed':not assigned and bool(rejected)})
    assigned,rejected=assign_characters(chars,[{'ordinal':0,'x':160.0}],20.0)
    tests.append({'name':'far_syllable_not_force_assigned','passed':not assigned and bool(rejected)})
    again=a.out/'second.musicxml'
    repeated=apply(p,target,again)
    tests.append({'name':'repeated_export_byte_idempotent','passed':target.read_bytes()==again.read_bytes()})
    (a.out/'plan.json').write_text(json.dumps(p,ensure_ascii=False,indent=2),encoding='utf-8')
    (a.out/'audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf-8')
(a.out/'results.json').write_text(json.dumps({'tests':tests,'all_passed':all(t['passed']for t in tests)},ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(tests,ensure_ascii=False,indent=2),flush=True)
assert all(t['passed']for t in tests)
