"""Read actual sealed MusicXML lyrics on14 additionally transcribed source rows."""
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1];ROUND=ROOT/'round76'
sys.path.insert(0,str(ROOT/'round72'))
from evaluate_lyric_text_controls import distance
from source_lyric_export import characters

load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
cjk=lambda s:''.join(c for c in s if '\u4e00'<=c<='\u9fff')

def main():
    manifest=ROUND/'frozen-before-expanded-lyric-transcription-v1.json'
    assert all(sha(p['path'])==p['sha256']for p in load(manifest))
    reference=ROUND/'expanded-lyric-reference-v1.json';cases=[]
    for c in load(reference)['rows']:
        folder=f'{c["work"]}/page-{c["page"]:02}'
        props=load(ROOT/'round74/lyric-candidates-v1'/folder/'audit.json')['plan']['proposals']
        props+=load(ROOT/'round75/lyric-additions-v4'/folder/'audit.json')['additions']
        before_count=len(props)
        for stage in ['lyric-additions-v1','lyric-additions-v3','final-candidates-v2']:
            added=load(ROUND/stage/folder/'audit.json')['additions']
            if stage=='final-candidates-v2':
                for r in added:r['note']={'x':r['first_attack_source_x']}
            props+=added
        oldfile=ROOT/'round75/lyric-additions-v4'/folder/'candidate.musicxml'
        newfile=ROUND/'final-candidates-v3'/folder/'candidate.musicxml'
        def actual(file,proposals):
            nodes={n.get('id'):n for n in ET.parse(file).getroot().iter('lyric')}
            selected=sorted([p for p in proposals if p['source_row_id']==c['row_id']],key=lambda p:p['note']['x'])
            return ''.join(cjk(nodes[p['id']].findtext('text',''))for p in selected)
        old=actual(oldfile,props[:before_count]);new=actual(newfile,props)
        row=next(r for r in load(ROUND/'source-enriched-rows-v1'/folder/'rows.json')['rows']if r['row_id']==c['row_id'])
        recognized=''.join(v['text']for v in characters(row))
        cases.append({**c,'old_actual_export':old,'new_actual_export':new,'enriched_text_hypotheses':recognized,
            'old_edits':distance(c['text'],old),'new_edits':distance(c['text'],new),
            'recognition_edits':distance(c['text'],recognized),'new_exact':c['text']==new,
            'candidate':str(newfile),'candidate_sha256':sha(newfile)})
    result={'rows':cases,'reference_characters':sum(len(c['text'])for c in cases),'reference_rows':len(cases),
        'old_actual_export_edits':sum(c['old_edits']for c in cases),'new_actual_export_edits':sum(c['new_edits']for c in cases),
        'enriched_text_hypothesis_edits':sum(c['recognition_edits']for c in cases),'new_exact_rows':sum(c['new_exact']for c in cases),
        'frozen_manifest_sha256':sha(manifest),'reference_sha256':sha(reference),'code_and_outputs_unchanged_after_transcription':True,
        'not_a_blind_or_full_score_benchmark':True,'all_original_requirements_met':False,'full_lyric_accuracy_verified':False}
    (ROUND/'expanded-lyric-evaluation-v1.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items()if k!='rows'},indent=2))
    for r in cases:print(r['work'],r['row_id'],r['text'],'=>',r['new_actual_export'],r['new_edits'])

if __name__=='__main__':main()
