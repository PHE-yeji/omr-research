"""Move a shared OCR punctuation token to the newly recovered source syllable."""
import copy
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
import cv2

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'round9'),str(ROOT.parent/'optimal-omr/scripts')]
from run_checks import schema
from lxml import etree
from xml_events import analyze
from source_repeated_glyph_v2 import plan as replan,apply

load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def case_data(work,page):
    folder=f'{work}/page-{page:02}'
    base=ROOT/'round76/final-candidates-v2'/folder/'candidate.musicxml'
    prior=ROOT/'round75/lyric-additions-v4'/folder/'audit.json'
    repeat=ROOT/'round76/lyric-additions-v3'/folder/'audit.json'
    priorrows=ROOT/'round75/spacing-rows-v3'/folder/'rows.json'
    currentrows=ROOT/'round76/source-enriched-rows-v1'/folder/'rows.json'
    fusedrows=ROOT/'round76/corroborated-rows-v1'/folder/'rows.json'
    old5=ROOT/'round72/lyric-rows-v5-server'/folder/'rows.json'
    source=ROOT/'round72/pages'/folder/'source.png';gray=cv2.imread(str(source),0)
    fused=load(fusedrows)['rows'];second=load(old5)['rows'];p=replan(gray,fused,second)
    reproduced=apply(fused,p)
    enriched=load(currentrows)['rows']
    # Extra typography annotations may differ; actual raw punctuation tokens must not.
    assert [[(c['text'],c['box'])for s in r['segments']for c in s['characters']]for r in reproduced]==[[
        (c['text'],c['box'])for s in r['segments']for c in s['characters']]for r in enriched]
    return {'root':ET.parse(base).getroot(),'previous_additions':load(prior)['additions'],
        'repeat_additions':load(repeat)['additions'],'prior_rows':load(priorrows)['rows'],
        'current_rows':enriched,'inputs':[base,prior,repeat,priorrows,currentrows,fusedrows,old5,source]}

def propose(root,previous_additions,repeat_additions,prior_rows,current_rows,inputs):
    nodes={l.get('id'):l for l in root.iter('lyric')};changes=[]
    for new in repeat_additions:
        if not new.get('source_repeat_match'):continue
        text=new['text'];tail=text[1:]
        if tail not in ['，',',','。','.','；',';','！','!','？','?']:continue
        if new['id']not in nodes or nodes[new['id']].findtext('text')!=text:continue
        rid=new['source_row_id'];now=next(r for r in current_rows if r['row_id']==rid)
        old=next(r for r in prior_rows if r['row_id']==rid)
        newchars=[c for s in now['segments']for c in s['characters']]
        oldchars=[c for s in old['segments']for c in s['characters']]
        located=[i for i,c in enumerate(newchars)if c['text']==text[0]and c['box']==new['source_box']and c.get('source_repeat_match')]
        if len(located)!=1:continue
        i=located[0]
        if i==0 or i+1>=len(newchars):continue
        punctuation=newchars[i+1]
        if punctuation['text']!=tail:continue
        shared=[j for j,c in enumerate(oldchars)if c['text']==tail and c['box']==punctuation['box']]
        if len(shared)!=1 or shared[0]==0:continue
        previous=oldchars[shared[0]-1]
        if newchars[i-1]['text']!=previous['text']or newchars[i-1]['box']!=previous['box']:continue
        full=previous['text']+tail
        owners=[p for p in previous_additions if p['source_row_id']==rid and p['verse']==new['verse']
            and p['source_box']==previous['box']and p['text']==full]
        if len(owners)!=1:continue
        owner=owners[0];lyric=nodes.get(owner['id'])
        if lyric is None or lyric.findtext('text')!=full:continue
        if owner['note_ordinal_with_rests']>=new['note_ordinal_with_rests']:continue
        changes.append({'lyric_id':owner['id'],'old_text':full,'new_text':previous['text'],
            'recovered_lyric_id':new['id'],'recovered_text':text,'shared_raw_punctuation_token':punctuation,
            'old_source_character':previous,'source_repeat_match':new['source_repeat_match'],
            'basis':'identical_raw_ocr_token_was_previously_attached_before_now_recovered_source_character',
            'reference_used':False})
    return changes

def export(work,page,output):
    output=Path(output);assert not output.exists();data=case_data(work,page)
    original=copy.deepcopy(data['root']);root=data['root'];changes=propose(**data)
    nodes={l.get('id'):l for l in root.iter('lyric')}
    for c in changes:nodes[c['lyric_id']].find('text').text=c['new_text']
    output.mkdir(parents=True);file=output/'candidate.musicxml'
    ET.ElementTree(root).write(file,encoding='utf-8',xml_declaration=True)
    schema().assertValid(etree.parse(str(file)));assert analyze(file)==analyze(data['inputs'][0])
    restored=copy.deepcopy(root);nodes={l.get('id'):l for l in restored.iter('lyric')}
    for c in changes:nodes[c['lyric_id']].find('text').text=c['old_text']
    assert ET.tostring(restored)==ET.tostring(original)
    result={'candidate':str(file.resolve()),'candidate_sha256':sha(file),'lyric_text_corrections':changes,
        'all_actual_music_events_preserved':True,'all_other_xml_fields_preserved':True,'all_previous_lyric_nodes_retained':True,
        'schema_valid':True,'reference_used':False,'full_lyric_accuracy_verified':False,
        'inputs':[{'path':str(p),'sha256':sha(p)}for p in data['inputs']]}
    (output/'audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');return result
