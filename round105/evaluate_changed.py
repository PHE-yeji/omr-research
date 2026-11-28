"""Independent source-pitch evaluation and original note invariants; never used in inference."""
import argparse
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as E

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'round103'))
from evaluate_results import identities,source_delta,verify,schema,load
sys.path.insert(0,str(ROOT/'round100'))
from evaluate import events
from clef_contract import require_only_pitch_clef_delta

# Original clefs/lines/accidentals read visually from the source. Evaluation only.
EXPECTED={
    ('manjianghong-c',3,3): ['G2']*5,
    ('manjianghong-c',3,4): ['G2','B(-1)2','G2','B(-1)2','D2','A2','B(-1)1','G2','D2','A2'],
    ('yingshanhong',3,7): ['G3','D4'],
}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--exports',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True);a=p.parse_args();assert not a.out.exists()
    validator=schema();pages=[];checked=0
    for row in load(a.exports/'results.json'):
        if(row['work'],row['page'])not in [('manjianghong-c',3),('yingshanhong',3)]:continue
        candidate=Path(row['candidate']);root,audit,mei=verify(candidate,validator)
        if row['work']=='manjianghong-c':before=ROOT/'round104/full-exports-v1/page-03/stage101/export/candidate.musicxml'
        else:before=ROOT/'round101/cohort38-v2/yingshanhong/page-03/candidate.musicxml'
        delta=source_delta(before,candidate);assert not delta['missing_original_source_ids']and not delta['new_source_ids']
        require_only_pitch_clef_delta(before.read_bytes(),candidate.read_bytes())
        by_measure={};changes=[]
        for c in delta['changed_original_source_ids']:
            assert len(c['before'])==len(c['after'])==1
            old,new=c['before'][0],c['after'][0]
            assert all(old[k]==new[k]for k in old if k!='pitch'),c
            assert new['part']==2 and new['staff']=='2'
            by_measure.setdefault(new['measure'],[]).append((new['onset'],c['source'],new['pitch']))
            changes.append({'source':c['source'],'before_pitch':old['pitch'],'after_pitch':new['pitch'],
                            'measure':new['measure'],'onset':new['onset'],'duration':new['duration']})
        for measure,values in by_measure.items():
            from fractions import Fraction
            values.sort(key=lambda v:(Fraction(v[0]),int(v[2][-1]),'CDEFGAB'.index(v[2][0])))
            wanted=EXPECTED[(row['work'],row['page'],measure)]
            assert [v[2]for v in values]==wanted,(row['work'],measure,values,wanted)
            checked+=len(values)
        # Every note field except corrected source pitch must survive, as must
        # all lyrics, dynamics, tempos, time, voice and imported staff clefs.
        pages.append(dict(work=row['work'],page=row['page'],changes=changes,
                          original_source_retention=True,note_fields_except_pitch_exact=True,
                          schema_valid=True,actual_imported_clefs_present=True,all_other_xml_exact=True,
                          candidate_sha256=audit['candidate_sha256']))
        print(row['work'],row['page'],'verified pitch corrections',len(changes),flush=True)
    assert checked==17
    a.out.write_text(json.dumps(dict(pages=pages,source_pitches_checked=checked,reference_used_only_for_evaluation=True,
        full_piano_score_verified=False,whole_score_accuracy_verified=False),ensure_ascii=False,indent=2),encoding='utf8')


if __name__=='__main__':main()
