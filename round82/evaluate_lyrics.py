"""Read actual final XML text against prior development controls and new source bar."""
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'round78'),str(ROOT/'round72')]
from evaluate_lyrics_v4 import proposals as old_proposals
from evaluate_lyric_text_controls import distance
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
cjk=lambda s:''.join(c for c in s if'\u4e00'<=c<='\u9fff')
def evaluate(reference,expanded):
    records=[]
    for row in load(reference)['rows']:
        folder=f"{row['work']}/page-{row['page']:02}"
        if expanded:rid=row['row_id']
        else:
            raw=load(ROOT/'round72/lyric-rows-v4'/folder/'rows.json')['rows'];rid=[r for r in raw if r['staff_index']==row['staff_index']][row['verse_index']]['row_id']
        proposals=old_proposals(folder)+load(ROOT/'round79/final-candidates-v1'/folder/'audit.json')['additions']+load(ROOT/'round82/final-candidates-v1'/folder/'audit.json')['additions']
        selected=sorted([r for r in proposals if r['source_row_id']==rid],key=lambda r:r['note']['x'])
        file=ROOT/'round82/final-candidates-v1'/folder/'candidate.musicxml';nodes={l.get('id'):l for l in ET.parse(file).getroot().iter('lyric')}
        actual=''.join(nodes[r['id']].findtext('text','')for r in selected if r['id']in nodes)
        records.append({**row,'actual_export':actual,'edits':distance(row['text'],cjk(actual)),'exact':row['text']==cjk(actual),'candidate':str(file)})
    return {'rows':records,'reference_characters':sum(len(r['text'])for r in records),'edits':sum(r['edits']for r in records),'exact_rows':sum(r['exact']for r in records),'development_not_blind':True,'punctuation_not_scored':True}
result={'known45':evaluate(ROOT/'round75/lyric-text-reference-v2.json',False),'expanded132':evaluate(ROOT/'round76/expanded-lyric-reference-v1.json',True),'additional86':evaluate(ROOT/'round77/additional-lyric-reference-v1.json',True)}
refs=load(ROOT/'round82/complete-bar-source-reference-v1.json')['bars'];new=[]
for b in refs:
    if not b.get('printed_lyrics'):continue
    file=ROOT/f"round82/final-candidates-v1/{b['work']}/page-{b['page']:02}/candidate.musicxml";root=ET.parse(file).getroot();m=root.findall('part')[b['part']-1].findall('measure')[b['measure']-1]
    actual=''.join(l.findtext('text','')for n in m.findall('note')for l in n.findall('lyric'));expected=''.join(t for on,t in b['printed_lyrics'])
    new.append({'work':b['work'],'page':b['page'],'part':b['part'],'measure':b['measure'],'source_transcription':expected,'actual_export':actual,'edits':distance(expected,cjk(actual))})
result['new_source_bar_lyrics']={'rows':new,'characters':sum(len(r['source_transcription'])for r in new),'edits':sum(r['edits']for r in new),'development_not_blind':True,'other_control_overlap_not_assessed':True}
result['full_lyric_accuracy_verified']=False
(ROOT/'round82/lyric-evaluation-v1.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps({k:{kk:vv for kk,vv in v.items()if kk!='rows'}if isinstance(v,dict)else v for k,v in result.items()},indent=2))
