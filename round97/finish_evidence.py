"""Assess existing outputs; reference text is never passed to recognition."""
import copy
import hashlib
import html
import json
import sys
from pathlib import Path
from xml.etree import ElementTree as E

ROOT = Path(__file__).resolve().parents[1]
R = ROOT / 'round97'
sys.path.insert(0, str(ROOT / 'round87/render-deps'))
from resvg_py import svg_to_bytes

def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))

def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')

def main():
    verified = load(R / 'verification-v2/results.json')
    assert verified['all32_code_replay_and_idempotence_pass']
    previous = load(ROOT / 'round96/source-row-evaluation-v2.json')
    rows = copy.deepcopy(previous['rows'])
    for row in rows:
        old = Path(row['candidate'])
        new = R / 'current-exports32-v1' / row['work'] / f'page-{row["page"]:02}' / 'candidate.musicxml'
        assert old.read_bytes() == new.read_bytes()
        row.update(candidate=str(new), revalidation='XML byte-identical to previously assessed complete row')
    folder = R / 'current-exports32-v1/jiewo/page-05'
    audit = load(folder / 'audit.json')
    current = E.parse(folder / 'candidate.musicxml').getroot()
    addition = audit['additions'][0]
    assert (addition['source_row_id'], addition['source_symbol'], addition['text']) == (5, 246, '而')
    row = load(audit['rows'])['rows'][5]
    source_sha = hashlib.sha256((Path(audit['case']) / 'source.png').read_bytes()).hexdigest()
    boxes = [c['box'] for segment in row['segments'] for c in segment['characters']]
    bound = []
    for owner, note in zip(audit['combined_native_owners'], current.findall('.//note')):
        proof = owner['source_proof']
        if proof is None:
            continue
        for lyric in note.findall('lyric'):
            for box in boxes:
                payload = json.dumps([source_sha, 5, box, proof['symbol_index'], lyric.get('number', '1')], sort_keys=True)
                identifier = 'source-page-lyric-' + hashlib.sha256(payload.encode()).hexdigest()[:20]
                if lyric.get('id') == identifier:
                    bound.append((owner['ordinal'], lyric.findtext('text')))
    assert bound == [(48, '而')], bound
    rows.append(dict(work='jiewo', page=5, row_id=5, expected_cjk='不言而喻啊',
        observed_cjk=''.join(t for _, t in bound), complete_text_equal=False,
        part=2, verse='1', selected_part_and_verse_equal=True,
        source_image=str(R / 'source-jiewo-p5-row5.png'), candidate=str(folder / 'candidate.musicxml')))
    save(R / 'source-row-evaluation-v1.json', dict(rows=rows,
        original5_full_rows_equal=sum(r['complete_text_equal'] for r in rows[:5]),
        all9_full_rows_equal=sum(r['complete_text_equal'] for r in rows),
        total=9, nonblind_development_controls=True, punctuation_and_melisma_not_assessed=True,
        full_lyric_accuracy_verified=False, general_goal_complete=False))
    clef_folder = R / 'current-exports32-v1/chishui/page-04'
    clef_xml = E.parse(clef_folder / 'candidate.musicxml').getroot()
    part = clef_xml.find("part[@id='P2']")
    assert part.findtext('measure/attributes/clef/sign') == 'F'
    assert part.findtext('measure/attributes/clef/line') == '4'
    assert part.findall('measure')[4].findtext('attributes/clef/sign') == 'F'
    ns = {'m': 'http://www.music-encoding.org/ns/mei'}
    mei = E.parse(clef_folder / 'imported.mei').getroot()
    assert any(c.get('shape') == 'F' and c.get('line') == '4' for c in mei.findall('.//m:staffDef/m:clef', ns))
    (R / 'current-chishui-p4.png').write_bytes(svg_to_bytes(
        svg_path=str(clef_folder / 'layout-01.svg'), background='white', width=1400,
        font_family='Microsoft YaHei'))
    save(R / 'current-clef-check-v1.json', dict(candidate=str(clef_folder / 'candidate.musicxml'),
        initial_P2_clef='F4', source_entry_measure=5, entry_P2_clef='F4',
        actual_import_has_F4=True, all32_staff_definitions_have_clefs=True,
        whole_score_accuracy_verified=False))
    report = '''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>当前识谱复核</title>
    <style>body{max-width:1100px;margin:32px auto;padding:0 20px;font:17px/1.8 sans-serif}img{max-width:100%}a{color:#175c83}pre{white-space:pre-wrap}</style>
    <h1>低音谱号漏显示：导出上下文缺失已修复</h1>
    <p>2026-11-25。截图对应《四渡赤水》第4页男声。原图和首轮读数均为 F4，旧导出在声部进入前缺少初始谱号。当前候选的初始定义和第5个本地小节均为 F4，实际导入也保留了低音谱号。</p>
    <p><a href="report-round84.html">原因、7处同类修复及前后对照</a> · <a href="round97/current-exports32-v1/chishui/page-04/candidate.musicxml">当前第4页 MusicXML</a></p>
    <img src="round97/current-chishui-p4.png" alt="当前第4页实际重排">
    <h2>新增音符后的歌词关联</h2>
    <p>当前32份输入回放通过；31份 XML 字节不变，仅《借我》第5页恢复歌词“而”，绑定到新恢复的 Cb4/Eb4 和弦起奏。实际导入的歌词在和弦事件上，staff 2 / layer 1，不会给第二个和弦成员重复加字。全新原图运行复现此结果。</p>
    <p>共7543个有音高节点、1152个歌词节点；这是节点数，不是准确率。12项本轮控制及36项相关依赖测试通过。原模型分数、坐标、所有旧音符及歌词保留。</p>
    <p>新增行原文“不言而喻啊”，当前仅绑上“而”，整行仍失败。原8行仍7/8，加上新行是7/9；这些是开发样例检查，不是盲测。标点和一字多音未完整验收。</p>
    <img src="round97/source-jiewo-p5-row5.png" alt="新增完整原谱歌词行">
    <img src="round97/verification-v2/jiewo-p5-after.png" alt="新增歌词实际重排">
    <p><a href="round97/verification-v2/results.json">实际导入与重放验证</a> · <a href="round97/source-row-evaluation-v1.json">完整歌词行检查</a> · <a href="round97/combined_lyrics.py">源身份歌词绑定实现</a></p>
    <h2>尚未完成</h2><p>四份完整乐谱的逐音节奏、全部歌词、一字多音和跨页合并；三张图片完整支持；肖邦自由华彩51/51均未验收。当前新图链也尚未整合所有历史节奏修复，不能据此宣称“完美支持”。原参考文字只用于评估。</p>
    <p>首版验证器误将和弦歌词查在单个 MEI note 内，失败日志已保留。修正为检查包含根音的 chord 事件后重新验证通过，MusicXML 未因这一验证器修正而改变。</p></html>'''
    (ROOT / 'report-round97.html').write_text(report, encoding='utf-8')
    print('Complete-row controls: 7/9; current F4 definitions and actual import verified.')

if __name__ == '__main__':
    main()
