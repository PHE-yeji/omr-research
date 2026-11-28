"""Evaluate actual candidate XML text on all177 previously transcribed characters."""
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1];ROUND=ROOT/'round78'
sys.path.insert(0,str(ROOT/'round72'))
from evaluate_lyric_text_controls import distance

load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
cjk=lambda s:''.join(c for c in s if '\u4e00'<=c<='\u9fff')

def proposals(folder):
    result=load(ROOT/'round74/lyric-candidates-v1'/folder/'audit.json')['plan']['proposals']
    for stage in ['round75/lyric-additions-v4','round76/lyric-additions-v1','round76/lyric-additions-v3',
                  'round76/final-candidates-v2','round77/final-candidates-v2','round78/final-candidates-v1','round78/final-candidates-v3']:
        rr=load(ROOT/stage/folder/'audit.json')['additions']
        if stage=='round76/final-candidates-v2':
            for r in rr:r['note']={'x':r['first_attack_source_x']}
        result+=rr
    return result

def evaluate(reference,expanded):
    cases=[]
    for case in load(reference)['rows']:
        folder=f'{case["work"]}/page-{case["page"]:02}'
        if expanded:rid=case['row_id']
        else:
            rows=load(ROOT/'round72/lyric-rows-v4'/folder/'rows.json')['rows']
            rid=[r for r in rows if r['staff_index']==case['staff_index']][case['verse_index']]['row_id']
        rr=[r for r in proposals(folder)if r['source_row_id']==rid]
        rr.sort(key=lambda r:r['note']['x'])
        before=ROOT/'round77/final-candidates-v2'/folder/'candidate.musicxml'
        final=ROUND/'final-candidates-v3'/folder/'candidate.musicxml'
        def actual(file):
            nodes={n.get('id'):n for n in ET.parse(file).getroot().iter('lyric')}
            return ''.join(nodes[r['id']].findtext('text','')for r in rr if r['id']in nodes)
        a,b=actual(before),actual(final)
        cases.append({**case,'source_row_id':rid,'old_actual_export':a,'new_actual_export':b,
            'old_edits':distance(case['text'],cjk(a)),'new_edits':distance(case['text'],cjk(b)),
            'new_exact':case['text']==cjk(b),'candidate':str(final),'candidate_sha256':sha(final)})
    return {'rows':cases,'reference_characters':sum(len(r['text'])for r in cases),'reference_rows':len(cases),
        'old_actual_export_edits':sum(r['old_edits']for r in cases),'new_actual_export_edits':sum(r['new_edits']for r in cases),
        'new_exact_rows':sum(r['new_exact']for r in cases),'reference_sha256':sha(reference),
        'development_controls_not_blind_test':True,'full_lyric_accuracy_verified':False,'punctuation_not_scored':True}

if __name__=='__main__':
    result={'known45':evaluate(ROOT/'round75/lyric-text-reference-v2.json',False),
        'expanded132':evaluate(ROOT/'round76/expanded-lyric-reference-v1.json',True),
        'additional':evaluate(ROOT/'round77/additional-lyric-reference-v1.json',True),
        'full_lyric_accuracy_verified':False,'whole_score_perfect_support_verified':False}
    (ROUND/'lyric-evaluation-v3.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:{x:y for x,y in v.items()if x!='rows'}if isinstance(v,dict)else v for k,v in result.items()},indent=2))
