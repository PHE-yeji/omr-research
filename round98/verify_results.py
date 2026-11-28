"""Verify source retention, actual imported lyric owners and fresh execution."""
import argparse
import copy
import json
import sys
from pathlib import Path
from xml.etree import ElementTree as E
import verovio
from lxml import etree
from interval_lyrics import attach, ROOT
from isolated_glyphs import load, sha

sys.path[:0] = [str(ROOT/'round9'),str(ROOT/'round87/render-deps')]
from run_checks import schema
from resvg_py import svg_to_bytes
NS = {'m':'http://www.music-encoding.org/ns/mei'}
XMLID = '{http://www.w3.org/XML/1998/namespace}id'

def placement(mei, addition, expected_staff):
    found = [n for n in mei.findall('.//m:note',NS)
             if n.get(XMLID)==f'interval98-{addition["ordinal"]}']
    assert len(found)==1,addition
    node = found[0]
    parents = {child:parent for parent in mei.iter()for child in parent}
    event = node
    if parents[node].tag=='{'+NS['m']+'}chord':
        event = parents[node]
        assert event.findall('m:note',NS)[0] is node
    syllables = event.findall(f'm:verse[@n="{addition["verse"]}"]/m:syl',NS)
    assert [''.join(s.itertext()).strip()for s in syllables]==[addition['text']],addition
    layer = staff = None
    ancestor = node
    while ancestor in parents:
        ancestor = parents[ancestor]
        if ancestor.tag=='{'+NS['m']+'}layer':layer=ancestor.get('n')
        if ancestor.tag=='{'+NS['m']+'}staff':
            staff=ancestor.get('n')
            break
    assert staff==str(expected_staff),(addition,staff,expected_staff)
    assert layer==addition['voice'],(addition,layer)
    return dict(ordinal=addition['ordinal'],text=addition['text'],part=addition['part'],
                source_row_id=addition['source_row_id'],source_symbol=addition['source_symbol'],
                staff=staff,layer=layer,verse=addition['verse'],
                placement='chord_attack' if event is not node else 'note')

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--out',type=Path,required=True)
    args = p.parse_args()
    out = args.out.resolve()
    out.mkdir(exist_ok=False)
    cohort = load(ROOT/'round98/current-exports32-v2/results.json')
    assert len(cohort['pages'])==32
    validator = schema()
    new = lyrics = pitches = unchanged = 0
    imported = []
    for page in cohort['pages']:
        path = Path(page['candidate'])
        a = load(path.with_name('audit.json'))
        assert sha(path)==page['candidate_sha256']
        assert all(sha(i['path'])==i['sha256']for i in a['inputs'])
        assert validator.validate(etree.parse(str(path))),list(validator.error_log)
        before = E.parse(page['source']).getroot()
        current = E.parse(path).getroot()
        replay, now = attach(a['case'],page['source'],Path(a['geometry_dir'])/'segmentation.json',
                             Path(a['geometry_dir'])/'systems.json',a['rows'])
        assert E.tostring(replay)==E.tostring(current)
        assert [(i['id'],i['text'])for i in now['additions']]==[(i['id'],i['text'])for i in a['additions']]
        repeated, again = attach(a['case'],path,Path(a['geometry_dir'])/'segmentation.json',
                                 Path(a['geometry_dir'])/'systems.json',a['rows'])
        assert not again['additions'] and E.tostring(repeated)==E.tostring(current)
        restored = copy.deepcopy(current)
        ids = {l['id']for l in a['additions']}
        for note in restored.findall('.//note'):
            for lyric in note.findall('lyric'):
                if lyric.get('id')in ids:note.remove(lyric)
        assert E.tostring(restored)==E.tostring(before)
        if not a['additions']:
            assert path.read_bytes()==Path(page['source']).read_bytes()
            unchanged += 1
        tk = verovio.toolkit()
        tk.setOptions({'inputFrom':'musicxml'})
        diagnostic = copy.deepcopy(current)
        parts = current.findall('part')
        counts = [max([int(n.findtext('staff','1'))for n in part.findall('.//note')]+[1])for part in parts]
        for addition in a['additions']:
            diagnostic.findall('.//note')[addition['ordinal']].set('id',f'interval98-{addition["ordinal"]}')
        assert tk.loadData(E.tostring(diagnostic,encoding='unicode'))
        mei = E.fromstring(tk.getMEI())
        assert all(d.find('m:clef',NS)is not None for d in mei.findall('.//m:staffDef',NS))
        for addition in a['additions']:
            global_staff = sum(counts[:addition['part']-1])+int(addition['staff'])
            imported.append(dict(work=page['work'],page=page['page'],**placement(mei,addition,global_staff)))
        if a['additions']:
            name=f'{page["work"]}-{page["page"]:02}'
            (out/f'{name}-actual.mei').write_text(tk.getMEI(),encoding='utf-8')
            (out/f'{name}-after.png').write_bytes(svg_to_bytes(svg_path=str(path.with_name('layout-01.svg')),
                background='white',width=1400,font_family='Microsoft YaHei'))
        new += len(a['additions'])
        lyrics += len(current.findall('.//lyric'))
        pitches += len(current.findall('.//pitch'))
        print(json.dumps(dict(work=page['work'],page=page['page'],new=len(a['additions']),verified=True)),flush=True)
    assert (new,lyrics,pitches,unchanged)==(19,1171,7543,24)
    fresh = ROOT/'round98/fresh-jiewo-p5-v2/export/score'
    fa = load(fresh/'audit.json')
    assert len(fa['additions'])==6
    assert sorted((a['text'],a['part'],a['voice'],a['source_symbol'])for a in fa['additions']) == sorted(
        (a['text'],a['part'],a['voice'],a['source_symbol'])for p in cohort['pages']
        if (p['work'],p['page'])==('jiewo',5)for a in p['new_lyrics'])
    assert [s['stage']for s in load(ROOT/'round98/fresh-jiewo-p5-v2/stages/completed-stages.json')]==[89,90,93,94,95,96,97]
    ga = load(Path(fa['geometry_dir'])/'geometry-audit.json')
    assert ga['historical_geometry_or_candidates_used'] is False
    prepared = load(fa['rows'])
    assert load(prepared['source_interval_binding']['source_rows'])['historical_ocr_rows_or_candidates_used'] is False
    previous = load(ROOT/'round97/checkpoint-files-v1.json')
    assert all(sha(i['path'])==i['sha256']for i in previous)
    seals = []
    for version in list(range(82,91))+[93,94,95,96]:
        files = load(ROOT/f'round{version}/checkpoint-files-v1.json')
        assert all(sha(i['path'])==i['sha256']for i in files)
        seals.append(dict(round=version,files=len(files),unchanged=True))
    result = dict(pages=32,new_lyrics=new,lyric_nodes=lyrics,pitched_nodes=pitches,
        unchanged_xml_bytes=unchanged,all_old_music_context_lyrics_exact=True,
        all32_replay_idempotence_schema_and_imported_clefs_pass=True,
        actual_imported_lyric_owners=imported,fresh_image_reproduces_six_additions=True,
        previous_round97_sealed_files_unchanged=len(previous),
        earlier_sealed_files=seals,
        original_scores_not_promoted=True,manual_reference_used_in_inference=False,
        full_lyric_accuracy_verified=False,whole_score_accuracy_verified=False,general_goal_complete=False)
    (out/'results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items()if k!='actual_imported_lyric_owners'}),flush=True)

if __name__=='__main__':
    main()
