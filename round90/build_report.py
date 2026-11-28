"""Focused before/after evidence, keeping the original full-row failures."""
import html
import json
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, unquote

ROOT = Path(__file__).resolve().parents[1]
load = lambda p: json.loads(p.read_text(encoding='utf-8'))
esc = lambda value: html.escape(str(value))
asset = lambda path: quote(Path(path).relative_to(ROOT).as_posix())


def main():
    verified = load(ROOT / 'round90/verification-v1/results.json')
    controls = (ROOT / 'round90/targeted-controls-final-v1.log').read_text(encoding='utf-8')
    assert 'Ran 41 tests' in controls and '\nOK' in controls
    evaluation = load(ROOT / 'round90/source-row-evaluation-v1.json')
    cohort = load(ROOT / 'round90/current-exports32-v1/results.json')
    names = {'taohua': '三月桃花心中开', 'chishui': '四渡赤水出奇兵',
             'jiewo': '借我 SATB', 'yingshanhong': '映山红'}
    bindings = []
    for row in verified['actual_imported_note_and_verse_placement']:
        bindings.append(f'<tr><td>{row["page"]}</td><td>{row["ordinal"]}</td><td>{row["source_symbol"]}</td>'
                        f'<td>{esc(row["text"])}</td><td>实际导入对应音符的第1段歌词相符</td></tr>')
    rows = []
    for row in evaluation['rows']:
        status = '全文一致' if row['complete_text_equal'] else '仍有漏字'
        rows.append(f'<tr><td>{names[row["work"]]} · 第{row["page"]}页</td>'
                    f'<td>{esc(row["expected_cjk"])}</td><td>{esc(row["observed_cjk"])}</td><td>{status}</td></tr>')
    changes = []
    for row in cohort['pages']:
        if row['source_parenthesized_onsets_added']:
            changes.append(f'<li>《映山红》第{row["page"]}页：增加{row["source_parenthesized_onsets_added"]}个起唱歌词；'
                           f'<a href="{asset(row["candidate"])}">候选 MusicXML</a> · '
                           f'<a href="{asset(Path(row["candidate"]).with_name("audit.json"))}">原图依据</a></li>')
    report = f'''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>括号内歌词的源图关联修复 · 第90轮</title><style>body{{font:17px/1.7 system-ui,sans-serif;max-width:1150px;margin:32px auto;padding:0 20px;color:#20252b}}h1{{line-height:1.3}}section{{margin:32px 0}}table{{border-collapse:collapse;width:100%;font-size:15px}}th,td{{padding:9px;text-align:left;border-bottom:1px solid #ddd;vertical-align:top}}img{{display:block;width:100%;height:auto;margin:16px 0}}.notice{{border-left:4px solid #a95516;padding:12px 18px;background:#fff6e9}}a{{color:#1751a3}}.scroll{{overflow:auto}}figure{{margin:24px 0}}figcaption{{color:#555}}</style>
<h1>补回5处括号内的“呦”，其余29个输出保持</h1><p>2026-11-25 · 第90轮 · 通用目标仍未完成</p>
<p>普通歌词关联只比较汉字字心与符头中心。《映山红》部分“（呦）”的括号把字心推到主音符旁边，导致有原图字形和 OCR 支持仍被拒绝。本轮核对完整括号字组的实际墨迹范围、唯一主音符、独立 homr 符头和原始写出器身份，再把文字写在该主音符上。</p>
<p class="notice">本轮只恢复起唱位置，不推断完整一字多音跨度。选定5行歌词仍只有3行全文一致；“来”和另一处衬词仍待查。完整音高、节奏、声部、歌词、跨页和华彩目标尚未验收。</p>
<section><h2>先核对原谱，纠正位置假设</h2><p>第2页第一处实际是单个二分音符，不能按“两音居中”处理。另两处有前置小装饰音，文字归主音符，未写到装饰音上。源图的5个对应位置如下：</p>
<img src="round90/source-five-groups.png" alt="5个括号内歌词及其对应主音符原图局部">
<p>算法不移动字或音符的坐标。原图裁剪的完整边缘用于复查括号顶部，避免紧裁文字带把括号顶部一行像素截掉。需要完整括号、实际字形、跨识别视图支持、唯一主音符和独立符头对应；证据不足时不加。</p></section>
<section><h2>实际核验结果</h2><ul><li>32个输入均通过 XSD 和实际导入，谱表定义均有谱号；3页增加5个歌词节点，29个候选文件字节不变。</li><li>原有音符、音高、时值、声部、谱表、连线、歌词和其他标记完全保留。当前总计1147个歌词候选，该数量不是准确率。</li><li>从原图重新运行第2页的本地模型、独立几何、OCR和导出，复现3处补词，歌词节点由31到34。</li><li>41项针对性测试通过，含擦除字、括号、符头的反例，重复应用不加重，以及同一源字形已关联别处时不重复。</li></ul>
<div class="scroll"><table><tr><th>原页</th><th>音符序号（含休止）</th><th>来源符号</th><th>文字</th><th>实际导入</th></tr>{''.join(bindings)}</table></div>
<ul>{''.join(changes)}</ul>
<p><a href="round90/current-exports32-v1/results.json">32输入结果</a> · <a href="round90/verification-v1/results.json">逐文件核验</a> · <a href="round90/targeted-controls-final-v1.log">41项测试</a> · <a href="round90/recognize_page.py">新图片入口</a> · <a href="report-round89.html">上一轮歌词候选与失败</a></p></section>
<section><h2>原图重新运行前后</h2><figure><img src="round89/fresh-yingshanhong-p2-v1/export/layout-01-resvg.png" alt="修复前第2页实际重排"><figcaption>修复前：3处括号内歌词未关联。</figcaption></figure>
<figure><img src="round90/fresh-yingshanhong-p2-v1/export/layout-01-resvg.png" alt="修复后第2页实际重排"><figcaption>修复后：3个“呦”出现在主音符下方，原有音乐内容保持；其他既有音乐错误未由此消除。</figcaption></figure></section>
<section><h2>完整选定歌词行仍按原要求检查</h2><div class="scroll"><table><tr><th>作品</th><th>原图参考汉字</th><th>实际导出汉字</th><th>结果</th></tr>{''.join(rows)}</table></div>
<p>原有参考未改动；5行仍为3行全文一致。恢复了“呦”，不等于补齐该行最后的“来”。这些是已见过谱的开发控制，未评估标点与完整一字多音跨度。</p></section>
<section><h2>检查原始 PDF 的信息上限</h2><p>4份原始 PDF 均未提取到中文歌词文本。《映山红》的原始位图为1080×1452、约131 DPI。直接提取原始嵌入位图并进行不同裁边、留白和双模型重读后，“来／米”分歧仍存在；没有把高分但有分歧的结果写进候选。</p>
<p><a href="round90/original-pdf-content-audit-v1.json">原 PDF 内容检查</a> · <a href="round90/native-pdf-ocr-probe-v1/results.json">原始位图重读结果</a></p></section>
<p class="notice">本轮新入口仍未组合所有历史节奏、漏音与震音修复。<a href="report-round86.html">第86轮累计28页候选</a>继续保留；新候选不能宣称四本完美。</p></html>'''
    target = ROOT / 'report-round90.html'
    target.write_text(report, encoding='utf-8')

    class CheckLinks(HTMLParser):
        def handle_starttag(self, tag, attrs):
            for name, value in attrs:
                if name in ['src', 'href']:
                    assert (ROOT / unquote(value)).exists(), value
    CheckLinks().feed(report)
    assert verified['parenthesized_onsets_added'] == 5 and verified['general_goal_complete'] is False
    print(str(target))


if __name__ == '__main__':
    main()
