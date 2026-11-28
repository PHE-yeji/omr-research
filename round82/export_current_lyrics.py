"""Append unique source-glyph lyrics only in source-corrected vocal bars."""
import copy
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'round82'),str(ROOT/'round78'),str(ROOT/'round77'),str(ROOT/'round76'),str(ROOT/'round75'),str(ROOT/'round72'),str(ROOT/'scripts'),str(ROOT/'round9'),str(ROOT.parent/'optimal-omr/scripts')]
from copisteria_current_lyrics import plan
from source_lyric_characters import characters
from source_glyph_groups import glyph_groups
from run_checks import schema
from lxml import etree
from xml_events import analyze
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def export(work,page,output):
    folder=f'{work}/page-{page:02}';case=ROOT/'round73/copisteria-first-v1'/folder;base=ROOT/'round82/music-candidates-v1'/folder/'candidate.musicxml'
    rowsfile=ROOT/'round82/vacant-lyric-rows-v1'/folder/'rows.json';data=load(rowsfile);rows={r['row_id']:r for r in data['rows']}
    assert data['source']['sha256']==sha(case/'source.png');p=plan(case,base,rowsfile)
    root=ET.parse(base).getroot();old=copy.deepcopy(root);nodes=list(root.iter('note'));events=analyze(base)[1];changed={(r['part'],r['measure'])for r in load(base.with_name('audit.json'))['measure_changes']}
    gray=cv2.imread(str(case/'source.png'),0);groups={rid:glyph_groups(gray,r)for rid,r in rows.items()};chars={(rid,c['text'],json.dumps(c['box'])):c for rid,r in rows.items()for c in characters(r)}
    previous=[]
    previous+=load(ROOT/'round74/lyric-candidates-v1'/folder/'audit.json')['plan']['proposals']
    for stage in ['round75/lyric-additions-v4','round76/lyric-additions-v1','round76/lyric-additions-v3','round76/final-candidates-v2','round77/final-candidates-v2','round78/final-candidates-v1','round78/final-candidates-v3','round79/final-candidates-v1']:
        previous+=load(ROOT/stage/folder/'audit.json')['additions']
    oldids={l.get('id')for l in root.iter('lyric')};used={(r['source_row_id'],json.dumps(r['source_box']))for r in previous if r['id']in oldids};additions=[];review=[]
    for proposal in p['proposals']:
        ordinal=proposal['note_ordinal_with_rests'];e=events[ordinal]
        if(e['part'],e['measure_index'])not in changed or e['chord']:continue
        if nodes[ordinal].findall('lyric'):continue
        rid=proposal['source_row_id'];key=(rid,json.dumps(proposal['source_box']))
        if key in used:continue
        char=chars.get((rid,proposal['text'][:1],json.dumps(proposal['source_box'])))
        if not char:continue
        glyph=char.get('source_glyph_proof')
        if not glyph or not any(all(glyph[k]==g[k]for k in ['box','ink_pixels','width','height'])for g in groups[rid]):continue
        if glyph['height']/glyph['width']<.25 and not char.get('source_horizontal_text_support'):continue
        if char['confidence']<.85 and not char.get('source_repeat_match'):continue
        identifier=proposal['id'];assert identifier not in oldids
        n=nodes[ordinal];l=ET.SubElement(n,'lyric',{'id':identifier,'number':proposal['verse'],'placement':'below'});ET.SubElement(l,'syllabic').text='single';ET.SubElement(l,'text').text=proposal['text']
        additions.append({**proposal,'source_glyph_proof':glyph,'source_isolated_support':char.get('source_isolated_support'),'all_existing_note_and_lyric_nodes_retained':True});used.add(key);oldids.add(identifier)
    output=Path(output);output.mkdir(parents=True,exist_ok=False);file=output/'candidate.musicxml';ET.ElementTree(root).write(file,encoding='utf-8',xml_declaration=True)
    schema().assertValid(etree.parse(str(file)));assert analyze(file)==analyze(base)
    restore=copy.deepcopy(root);added={r['id']for r in additions}
    for n in restore.iter('note'):
        for l in n.findall('lyric'):
            if l.get('id')in added:n.remove(l)
    assert ET.tostring(restore)==ET.tostring(old)
    inputs=[base,base.with_name('audit.json'),case/'source.png',rowsfile]
    result={'candidate':str(file.resolve()),'candidate_sha256':sha(file),'plan':p,'additions':additions,'review':review,'all_existing_music_and_lyric_nodes_exact':True,'schema_valid':True,'reference_used':False,
        'inputs':[{'path':str(f),'sha256':sha(f)}for f in inputs],'full_lyric_accuracy_verified':False,'whole_score_perfect_support_verified':False}
    (output/'audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');return result
