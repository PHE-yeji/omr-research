import argparse
import copy
import hashlib
import json
import sys
from pathlib import Path
from xml.etree import ElementTree as E

from source_text_dynamics import ROOT,prepare,load,sha

sys.path.insert(0,str(ROOT/'round9'))
from run_checks import schema
from lxml import etree

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args();out=args.out.resolve();out.mkdir(parents=True,exist_ok=False)
    cohort=load(ROOT/'round101/cohort38-v2/results.json');assert cohort['success_count']==38
    validator=schema();records=[]
    for page in cohort['pages']:
        candidate=Path(page['candidate']);audit=load(candidate.with_name('audit.json'))
        assert sha(candidate)==page['candidate_sha256']
        assert all(sha(p['path'])==p['sha256'] for p in audit['inputs'])
        assert validator.validate(etree.parse(str(candidate))),list(validator.error_log)
        root=E.parse(candidate).getroot();before=E.parse(page['source']).getroot()
        assert [E.tostring(n) for n in root.findall('.//note')]==[E.tostring(n) for n in before.findall('.//note')]
        restore=copy.deepcopy(root)
        for delta in sorted(audit['removed_dynamics'],key=lambda d:(d['part'],d['measure'],d['candidate_child_index'])):
            node=E.fromstring(delta['candidate_xml']);node.tail=delta['candidate_tail']
            restore.findall('part')[delta['part']-1].findall('measure')[delta['measure']-1].insert(delta['candidate_child_index'],node)
        assert E.tostring(restore)==E.tostring(before),'Unexpected XML delta'
        again,repeated=prepare(audit['case'],candidate,audit['rows'],audit['combined_native_owners'])
        assert E.tostring(again)==E.tostring(root) and repeated['removed_dynamics']==[]
        assert len(repeated['repeated_proved_removals'])==len(audit['removed_dynamics'])
        mei=E.parse(candidate.with_name('imported.mei')).getroot();ns={'m':'http://www.music-encoding.org/ns/mei'}
        assert all(s.find('m:clef',ns)is not None for s in mei.findall('.//m:staffDef',ns))
        new_pdf=page['work']=='manjianghong-c'
        if new_pdf:
            assert not root.find('part').findall('.//dynamics')
            assert not mei.findall('.//m:dynam[@staff="1"]',ns)
            text=''.join(n.text or '' for n in root.find('part').findall('.//lyric/text'))
            imported=''.join(''.join(s.itertext()) for st in mei.findall('.//m:staff[@n="1"]',ns) for s in st.findall('.//m:syl',ns))
            assert text==imported
        records.append(dict(work=page['work'],page=page['page'],removed=len(audit['removed_dynamics']),
            all_other_xml_exact=True,idempotent=True,schema_valid=True,actual_imported_clefs_defined=True,
            pitched_nodes=len(root.findall('.//pitch')),lyric_nodes=len(root.findall('.//lyric'))))
        print(json.dumps(records[-1],ensure_ascii=False),flush=True)
    seals=[]
    for version in [99,100]:
        files=load(ROOT/f'round{version}/checkpoint-files-v1.json')
        assert all(sha(p['path'])==p['sha256'] for p in files)
        seals.append(dict(round=version,unchanged_files=len(files)))
    result=dict(pages=records,removed_dynamics=sum(p['removed'] for p in records),
        pitched_nodes=sum(p['pitched_nodes'] for p in records),lyric_nodes=sum(p['lyric_nodes'] for p in records),
        every_other_xml_node_exact=True,old_seals=seals,whole_score_accuracy_verified=False,
        note_triplet_clef_and_full_lyric_goal_complete=False,general_goal_complete=False)
    assert result['removed_dynamics']==197
    assert (result['pitched_nodes'],result['lyric_nodes'])==(9454,1264)
    (out/'results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps({k:v for k,v in result.items() if k!='pages'},ensure_ascii=False),flush=True)

if __name__=='__main__':main()
