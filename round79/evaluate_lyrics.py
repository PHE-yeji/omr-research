"""Evaluate actual exported lyrics; source references never feed inference."""
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'round78'),str(ROOT/'round72')]
from evaluate_lyrics_v4 import proposals as previous_proposals
from evaluate_lyric_text_controls import distance
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
cjk=lambda s:''.join(c for c in s if '\u4e00'<=c<='\u9fff')
def evaluate(reference,expanded):
    records=[]
    for row in load(reference)['rows']:
        folder=f"{row['work']}/page-{row['page']:02}"
        if expanded:rid=row['row_id']
        else:
            baseline=load(ROOT/'round72/lyric-rows-v4'/folder/'rows.json')['rows'];rid=[r for r in baseline if r['staff_index']==row['staff_index']][row['verse_index']]['row_id']
        candidates=previous_proposals(folder)+load(ROOT/'round79/final-candidates-v1'/folder/'audit.json')['additions']
        selected=sorted([r for r in candidates if r['source_row_id']==rid],key=lambda r:r['note']['x'])
        file=ROOT/'round79/final-candidates-v2'/folder/'candidate.musicxml';nodes={l.get('id'):l for l in ET.parse(file).getroot().iter('lyric')}
        actual=''.join(nodes[r['id']].findtext('text','')for r in selected if r['id']in nodes)
        records.append({**row,'actual_export':actual,'edits':distance(row['text'],cjk(actual)),'exact':row['text']==cjk(actual),'candidate':str(file)})
    return {'rows':records,'reference_characters':sum(len(r['text'])for r in records),'edits':sum(r['edits']for r in records),'exact_rows':sum(r['exact']for r in records),'development_not_blind':True,'punctuation_not_scored':True}
result={'known45':evaluate(ROOT/'round75/lyric-text-reference-v2.json',False),'expanded132':evaluate(ROOT/'round76/expanded-lyric-reference-v1.json',True),'additional86':evaluate(ROOT/'round77/additional-lyric-reference-v1.json',True)}
changed=[]
for page,bar,expected in [(6,2,'乌江天险'),(6,8,'丢烟枪啊'),(7,7,'弃烟枪啊')]:
    file=ROOT/f'round79/final-candidates-v2/chishui/page-{page:02}/candidate.musicxml';m=ET.parse(file).getroot().findall('part')[0].findall('measure')[bar-1]
    actual=''.join(l.findtext('text','')for n in m.findall('note')for l in n.findall('lyric'));changed.append({'page':page,'part':1,'measure':bar,'source_transcription':expected,'actual_export':actual,'edits':distance(expected,cjk(actual)),'development_control':True})
result['changed_vocal_bars']={'rows':changed,'characters':12,'edits':sum(r['edits']for r in changed),'overlap_with_other_controls_not_assessed':True}
result['full_lyric_accuracy_verified']=False
(ROOT/'round79/lyric-evaluation-v1.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:{kk:vv for kk,vv in v.items()if kk!='rows'}if isinstance(v,dict)else v for k,v in result.items()},indent=2))
