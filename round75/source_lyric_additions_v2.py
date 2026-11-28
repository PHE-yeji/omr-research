"""Withhold source single-horizontal-stroke candidates from automatic lyrics."""
import copy
import json
import xml.etree.ElementTree as ET
from pathlib import Path
from source_lyric_additions import export as prototype,sha,schema,analyze,etree,ROOT

def export(work,page,output):
    output=Path(output);assert not output.exists()
    stage=prototype(work,page,output/'pre-ambiguity-stage')
    root=ET.parse(stage['candidate']).getroot()
    deferred=[r for r in stage['additions']if r['source_glyph_proof']['height']/r['source_glyph_proof']['width']<.25]
    remove={r['id']for r in deferred}
    for note in root.iter('note'):
        for lyric in note.findall('lyric'):
            if lyric.get('id')in remove:note.remove(lyric)
    additions=[r for r in stage['additions']if r['id']not in remove]
    target=output/'candidate.musicxml'
    ET.ElementTree(root).write(target,encoding='utf-8',xml_declaration=True)
    schema().assertValid(etree.parse(str(target)))
    base=ROOT/f'round74/combined-candidates-v2/{work}/page-{page:02}/candidate.musicxml'
    assert analyze(base)==analyze(target)
    restored=copy.deepcopy(root);added={r['id']for r in additions}
    for note in restored.iter('note'):
        for lyric in note.findall('lyric'):
            if lyric.get('id')in added:note.remove(lyric)
    assert ET.tostring(restored)==ET.tostring(ET.parse(base).getroot())
    result={**stage,'candidate':str(target.resolve()),'candidate_sha256':sha(target),
        'additions':additions,'horizontal_stroke_review':[{**r,
            'reason':'single_horizontal_source_glyph_does_not_distinguish_chinese_one_from_melisma_or_dash'}for r in deferred],
        'pre_ambiguity_stage_audit':str((output/'pre-ambiguity-stage/audit.json').resolve()),
        'all_previous_music_and_lyrics_preserved':True,'automatic_horizontal_stroke_classification':False}
    (output/'audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    return result
