import argparse
import json
import traceback
from pathlib import Path
from xml.etree import ElementTree as E

from recognize_page import export,ROOT,load,sha

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args();out=args.out.resolve();out.mkdir(parents=True,exist_ok=False)
    cases=[dict(work=p['work'],page=p['page'],candidate=p['candidate'])
           for p in load(ROOT/'round99/current-exports32-v1/results.json')['pages']]
    cases.extend(dict(work='manjianghong-c',page=p['page'],candidate=p['candidate'])
                 for p in load(ROOT/'round100/first-pass-results-v1.json'))
    results=[]
    for case in cases:
        previous=Path(case['candidate']).parent
        folder=out/case['work']/f'page-{case["page"]:02}'
        try:
            result=export(previous,folder)
            root=E.parse(result['candidate']).getroot();old=E.parse(case['candidate']).getroot()
            assert [E.tostring(n) for n in root.findall('.//note')]==[E.tostring(n) for n in old.findall('.//note')]
            record=dict(**case,source=case['candidate'],source_sha256=sha(case['candidate']),
                success=True,removed_dynamics=result['removed_dynamics'],
                lyric_nodes=result['lyric_nodes'],pitched_nodes=len(root.findall('.//pitch')))
            record.update(candidate=result['candidate'],candidate_sha256=result['candidate_sha256'])
        except Exception:
            error=traceback.format_exc();record=dict(**case,success=False,error=error)
            folder.mkdir(parents=True,exist_ok=True);(folder/'failure.log').write_text(error,encoding='utf8')
        results.append(record)
        (out/'progress.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf8')
        print(json.dumps({k:record[k] for k in ['work','page','success']},ensure_ascii=False),
              'removed',len(record.get('removed_dynamics',[])),flush=True)
    summary=dict(pages=results,pages_count=len(results),success_count=sum(r['success'] for r in results),
        removed_dynamics=sum(len(p.get('removed_dynamics',[])) for p in results),
        whole_score_accuracy_verified=False,general_goal_complete=False)
    (out/'results.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf8')

if __name__=='__main__':main()
