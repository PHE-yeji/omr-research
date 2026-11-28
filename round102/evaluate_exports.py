"""Evaluate the complete alternate-scale chain; never used by inference."""
import argparse
import json
import sys
from pathlib import Path
from xml.etree import ElementTree as E

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'round100'))
from evaluate import events,signature

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args();assert not args.out.exists()
    reference=json.loads((ROOT/'round100/evaluation-only/vocal-reference-v2.json').read_text(encoding='utf8'))
    spans=json.loads((ROOT/'round100/evaluation-only/vocal-spans-reference-v1.json').read_text(encoding='utf8'))
    pages=[];ns={'m':'http://www.music-encoding.org/ns/mei'}
    for page,(first,last) in enumerate(reference['page_measures'],1):
        path=ROOT/f'round102/exports3072-v1/page-{page:02}/stage101/export/candidate.musicxml'
        if not path.is_file():pages.append(dict(page=page,ready=False));continue
        audit=json.loads(path.with_name('audit.json').read_text(encoding='utf8'))
        root=E.parse(path).getroot();part=root.find('part');notes=events(part);bad=[];words=[];lyric_errors=[]
        actual_slurs=[];opened={};ties=[]
        for i,number in enumerate(range(first,last+1)):
            expected=reference['measures'][str(number)];actual=notes[i] if i<len(notes) else []
            if [signature(n) for n in expected]!=[signature(n) for n in actual]:
                bad.append(dict(measure=number,expected=expected,actual=actual))
            for e in expected:
                if e['lyric'] and [n['lyric'] for n in actual if n['onset']==e['onset']]!=[e['lyric']]:
                    lyric_errors.append(dict(measure=number,onset=e['onset'],expected=e['lyric']))
            for n in actual:
                words.append(n['lyric']);key=dict(measure=number,onset=n['onset'],pitch=n['pitch'])
                for s in n['slurs']:
                    ident=s.get('number','1')
                    if s['type']=='start':opened[ident]=key
                    elif s['type']=='stop':actual_slurs.append(dict(start=opened.pop(ident,None),stop=key))
                ties.extend(dict(**key,type=t) for t in n['ties'])
        wanted=[dict(start=dict(measure=s['measure'],**s['start']),stop=dict(measure=s['measure'],**s['stop']))
                for s in spans['slurs'] if first<=s['measure']<=last]
        canon=lambda v:json.dumps(v,sort_keys=True)
        slur_match=len(set(map(canon,wanted))&set(map(canon,actual_slurs)))
        expected_words=''.join(n['lyric'] for number in range(first,last+1) for n in reference['measures'][str(number)])
        mei=E.parse(path.with_name('imported.mei')).getroot()
        imported_words=''.join(''.join(s.itertext()) for st in mei.findall('.//m:staff[@n="1"]',ns) for s in st.findall('.//m:syl',ns))
        record=dict(page=page,ready=True,candidate=str(path),vocal_pitched_notes=sum(n['pitch']!='R' for m in notes for n in m),
            source_pitched_notes=sum(n['pitch']!='R' for number in range(first,last+1) for n in reference['measures'][str(number)]),
            actual_measures=len(notes),source_measures=last-first+1,pitch_onset_duration_failures=bad,
            lyrics=''.join(words),expected_lyrics=expected_words,lyric_text_exact=''.join(words)==expected_words,
            imported_lyric_text_exact=imported_words==expected_words,lyric_onset_errors=lyric_errors,
            expected_slurs=len(wanted),exact_source_slurs=slur_match,actual_slurs=actual_slurs,actual_ties=ties,
            unclosed_slurs=opened,vocal_dynamic_nodes=len(part.findall('.//dynamics')),
            removed_false_dynamics=len(audit['removed_dynamics']),all_pitched_nodes=len(root.findall('.//pitch')),
            schema_valid=audit['schema_valid'],import_succeeded=audit['import_succeeded'])
        pages.append(record)
    result=dict(diagnostic_alternative_only=True,default_changed=False,reference_used_only_for_evaluation=True,
                inference_uses_same_source_ocr_and_geometry_cache=True,pages=pages,whole_score_accuracy_verified=False,
                piano_all_notes_and_rhythm_verified=False,general_goal_complete=False)
    args.out.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
    for r in pages:
        print(json.dumps({k:v for k,v in r.items() if k not in ['actual_slurs','actual_ties','lyrics','expected_lyrics','pitch_onset_duration_failures']},ensure_ascii=False))

if __name__=='__main__':main()
