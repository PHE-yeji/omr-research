"""Undo one derived punctuation token when its source glyph is proved literal 一.

The old decoder and prior lyric proposal must own the exact dash and preceding
syllable. Only that trailing token changes; every original musical node remains.
"""
import copy
import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from fractions import Fraction as F
from pathlib import Path
import cv2

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'round9'),str(ROOT.parent/'optimal-omr/scripts')]
from source_literal_one import classify
from source_lyric_corroboration import overlap
from xml_events import analyze
from run_checks import schema
from lxml import etree

load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def case_data(work,page):
    folder=f'{work}/page-{page:02}'
    base=ROOT/'round76/lyric-additions-v3'/folder/'candidate.musicxml'
    source=ROOT/'round72/pages'/folder/'source.png'
    pitch=ROOT/'round74/source-pitch-candidates-v1'/folder/'candidate.musicxml'
    clock=ROOT/'round74/combined-candidates-v2'/folder/'audit.json'
    enriched=ROOT/'round76/source-enriched-rows-v1'/folder/'rows.json'
    old4=ROOT/'round72/lyric-rows-v4'/folder/'rows.json'
    old5=ROOT/'round72/lyric-rows-v5-server'/folder/'rows.json'
    oldplan=ROOT/'round74/lyric-candidates-v1'/folder/'audit.json'
    audit=base.with_name('audit.json')
    return {'root':ET.parse(base).getroot(),'current_audit':load(audit),'old_plan':load(oldplan)['plan'],
        'old_rows':load(old4)['rows'],'enriched_rows':load(enriched)['rows'],'other_rows':load(old5)['rows'],
        'gray':cv2.imread(str(source),0),'pitch_notes':list(ET.parse(pitch).getroot().iter('note')),
        'pitch_events':analyze(pitch)[1],
        'removed':{int(i)for i,r in load(clock)['synthetic_tail_changes'].items()if r['remove']},
        'inputs':[base,source,pitch,clock,enriched,old4,old5,oldplan,audit]}

def propose(root,current_audit,old_plan,old_rows,enriched_rows,other_rows,gray,pitch_notes,pitch_events,removed,inputs):
    notes=list(root.iter('note'));retained=[i for i in range(len(pitch_notes))if i not in removed]
    assert len(retained)==len(notes)
    native=dict(zip(retained,notes));by_id={l.get('id'):l for l in root.iter('lyric')}
    changes=[];seen=set()
    for current in current_audit['plan']['proposals']:
        support=current.get('source_horizontal_text_support')
        if not support or current['text']!='一':continue
        rid=current['source_row_id'];verse=current['verse'];ordinal=current['note_ordinal_with_rests']
        row=next((r for r in enriched_rows if r['row_id']==rid),None)
        if row is None:continue
        chars=[c for s in row['segments']for c in s['characters']if c['text']=='一'and c['box']==current['source_box']]
        if len(chars)!=1:continue
        proved=classify(row,chars[0],gray,other_rows)
        if proved is None or proved!=support:continue
        target=[l for l in native[ordinal].findall('lyric')if l.get('number','1')==verse and l.findtext('text')=='一']
        if len(target)!=1:continue
        raw=next((r for r in old_rows if r['row_id']==rid),None)
        if raw is None:continue
        tokens=[c for s in raw['segments']for c in s['characters']]
        for i,dash in enumerate(tokens):
            if i==0 or dash['text']not in ['—','―']or overlap(dash['box'],proved['original_glyph'])<.8:continue
            previous=tokens[i-1]
            if not(len(previous['text'])==1 and '\u4e00'<=previous['text']<='\u9fff'):continue
            old_text=previous['text']+dash['text']
            proposals=[p for p in old_plan['proposals']if p['source_row_id']==rid and p['verse']==verse
                and p['source_box']==previous['box']and p['text']==old_text]
            if len(proposals)!=1:continue
            owner=proposals[0];before=owner['note_ordinal_with_rests'];old=by_id.get(owner['id'])
            if old is None or old.findtext('text')!=old_text or before>=ordinal:continue
            a,b=pitch_events[before],pitch_events[ordinal]
            if any(a[k]!=b[k]for k in ['part','voice','staff']):continue
            if any(not pitch_events[j]['chord']or any(pitch_events[j][k]!=a[k]for k in ['part','measure_index','onset','voice','staff'])for j in range(before+1,ordinal)):continue
            if b['measure_index']<a['measure_index']:continue
            if b['measure_index']==a['measure_index']and F(b['onset'])<F(a['onset'])+F(a['duration']):continue
            if owner['id']in seen:continue
            seen.add(owner['id'])
            changes.append({'lyric_id':owner['id'],'old_text':old_text,'new_text':previous['text'],
                'previous_native_note_ordinal':before,'literal_one_native_note_ordinal':ordinal,
                'literal_one_lyric_id':target[0].get('id'),'raw_dash':dash,
                'raw_preceding_character':previous,'literal_one_support':proved,
                'basis':'the_same_original_ocr_dash_glyph_is_now_source_corroborated_literal_one',
                'reference_used':False})
    return changes

def export(work,page,output):
    output=Path(output);assert not output.exists()
    data=case_data(work,page);root=data['root'];original=copy.deepcopy(root)
    changes=propose(**data);nodes={l.get('id'):l for l in root.iter('lyric')}
    for change in changes:nodes[change['lyric_id']].find('text').text=change['new_text']
    output.mkdir(parents=True);target=output/'candidate.musicxml'
    ET.ElementTree(root).write(target,encoding='utf-8',xml_declaration=True)
    schema().assertValid(etree.parse(str(target)))
    base=data['inputs'][0];assert analyze(base)==analyze(target)
    restored=copy.deepcopy(root);by_id={l.get('id'):l for l in restored.iter('lyric')}
    for change in changes:by_id[change['lyric_id']].find('text').text=change['old_text']
    assert ET.tostring(restored)==ET.tostring(original)
    result={'candidate':str(target.resolve()),'candidate_sha256':sha(target),'lyric_text_corrections':changes,
        'all_actual_music_events_preserved':True,'all_other_xml_nodes_and_fields_preserved':True,
        'all_previous_lyric_nodes_retained':True,'schema_valid':True,
        'inputs':[{'path':str(p),'sha256':sha(p)}for p in data['inputs']],
        'full_lyric_accuracy_verified':False,'whole_score_perfect_support_verified':False,'reference_used':False}
    (output/'audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    return result
