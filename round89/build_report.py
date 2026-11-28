"""Report current lyric candidates and actual full-row evaluation failures."""
import html
import json
from pathlib import Path
from urllib.parse import quote, unquote
from html.parser import HTMLParser

ROOT = Path(__file__).resolve().parents[1]
load = lambda p: json.loads(p.read_text(encoding='utf-8'))
esc = lambda value: html.escape(str(value))
asset = lambda path: quote(Path(path).relative_to(ROOT).as_posix())


def main():
    cohort = load(ROOT / 'round89/current-exports32-v2/results.json')
    verification = load(ROOT / 'round89/checkpoint-verification-v1.json')
    evaluation = load(ROOT / 'round89/source-row-evaluation-v1.json')
    controls = (ROOT / 'round89/targeted-controls-final-v2.log').read_text(encoding='utf-8')
    assert 'Ran 35 tests' in controls and '\nOK' in controls
    names = {'taohua': '三月桃花心中开', 'chishui': '四渡赤水出奇兵',
             'jiewo': '借我 SATB', 'yingshanhong': '映山红'}
    table = []
    for row in evaluation['rows']:
        state = '全文一致' if row['whole_selected_row_text_equal'] else '有漏字'
        table.append(f'<tr><td>{names[row["work"]]} · 第{row["page"]}页</td>'
                     f'<td>{esc(row["expected_cjk"])}</td><td>{esc(row["observed_cjk"])}</td><td>{state}</td></tr>')
    pages = []
    for row in cohort['pages']:
        pages.append(f'<tr><td>{esc(names.get(row["work"], row["work"]))}</td><td>{row["page"]}</td>'
                     f'<td>{row["lyrics"]}</td><td>{row["review_items"]}</td>'
                     f'<td><a href="{asset(row["candidate"])}">MusicXML</a></td></tr>')
    examples = []
    for work, page, version in [('taohua', 1, 2), ('chishui', 4, 1), ('jiewo', 4, 1), ('yingshanhong', 2, 1)]:
        folder = ROOT / f'round89/fresh-{work}-p{page}-v{version}'
        audit = load(folder / 'export/audit.json')
        image = folder / 'export/layout-01-resvg.png'
        examples.append(f'<article><h2>{names[work]} · 第{page}页</h2>'
                        f'<p>从原图独立重跑模型、homr 几何及本地 OCR，导出{audit["lyric_nodes"]}个歌词候选。'
                        f'<a href="{asset(audit["candidate"])}">MusicXML</a> · '
                        f'<a href="{asset(folder / "export/audit.json")}">来源审计及待查项</a></p>'
                        f'<img src="{asset(image)}" alt="{names[work]}新图片流程实际重排">'
                        '<p>该图是候选文件实际重排，不能据此宣称原谱全部音高、节奏及歌词正确。</p></article>')
    report = f'''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>中文歌词接入新图片流程 · 第89轮</title><style>body{{font:17px/1.7 system-ui,sans-serif;max-width:1120px;margin:32px auto;padding:0 20px;color:#20252b}}h1{{line-height:1.3}}section,article{{margin:34px 0}}table{{border-collapse:collapse;width:100%;font-size:15px}}th,td{{padding:9px;text-align:left;border-bottom:1px solid #ddd;vertical-align:top}}img{{display:block;width:100%;height:auto;margin:16px 0}}.notice{{border-left:4px solid #ae5511;padding:12px 18px;background:#fff6e9}}a{{color:#1751a3}}.scroll{{overflow:auto}}</style>
<h1>中文歌词已接入新图片流程，实测仍有漏字</h1><p>2026-11-25 · 第89轮 · “解决通用问题”仍在进行</p>
<p>现在可以从新的页图运行本地乐谱模型、独立 homr 几何、双模型 OCR、原图字形核对和歌词关联，保留所有首轮预测。32个输入的原图 OCR 已完成，当前导出<strong>{cohort["lyric_nodes"]}个歌词候选</strong>；4个无歌词图片输入仍为0歌词。</p>
<p class="notice">选定5行原图逐行核对：3行全文一致，2行仍漏字。新入口也尚未接入完整节奏、漏音恢复、震音、跨页声部与歌词合并、完整一字多音跨度和自由华彩处理，不能替代第86轮的累计候选，更不能算四本完美。</p>
<section><h2>原图逐行核对的真实结果</h2><div class="scroll"><table><tr><th>作品及原页</th><th>原图参考汉字</th><th>实际导出汉字</th><th>结果</th></tr>{''.join(table)}</table></div>
<p>仅在评估中使用原图转录；它们是已见过谱的开发控制，不是未知谱盲测。此处未评估标点和完整一字多音跨度。5行已导出字符的声部及段号符合选定参考，但不证明全部歌词角色正确。</p>
<p>《映山红》的“呦”居中写在两个音之间，普通按字中心找单音的关联未通过；“来”和《三月桃花》的一个衬词仍有 OCR 分歧。失败和待查项均保留。</p></section>
<section><h2>本轮接通与修复</h2><ul><li>多段歌词按实际基线分别关联；演唱角色标签“男中／男齐／女男高”等完整排除，括号内演唱的“呦”保留为待关联文字。</li>
<li>在相同声部、拍点、时值且原图符头重合的已明确和弦中，只给根音分配一次歌词。</li><li>复用原图字形与字体位置核对，处理8像素字形落在7.8像素连续阈值边界的情况；另要求第二模型及隔离字形重读同时支持。32个输入共新增2项此类来源证明，未修改识别文字或分数。</li>
<li>32个输出均通过 XSD 及实际导入，谱表定义均有谱号；加歌词前后的音乐、时值、起点、声部、谱表、连线与其他标记完全保持。</li><li>35项针对性测试通过，含擦除源字形后停止添加、第二次应用不重复、复合声部标签和“一”字缺少第二模型证据时不采用。</li></ul>
<p><a href="round89/current-exports32-v2/results.json">32个当前结果</a> · <a href="round89/source-row-evaluation-v1.json">原图5行评估</a> · <a href="round89/checkpoint-verification-v1.json">当前文件核验</a> · <a href="round89/targeted-controls-final-v2.log">35项测试</a> · <a href="round89/recognize_page.py">新图片入口</a> · <a href="report-round86.html">原累计28页候选报告</a></p></section>
<section><h2>逐页候选</h2><div class="scroll"><table><tr><th>作品/输入</th><th>原页</th><th>歌词候选节点</th><th>待查项</th><th>输出</th></tr>{''.join(pages)}</table></div><p>节点数量不是准确率或歌词覆盖率。</p></section>
<section><h2>从原图全部重新运行的4个示例</h2>{''.join(examples)}</section>
<p class="notice">保留旧累计候选与所有失败结果。没有把手抄参考、作品名或预期歌词字数输入识别。</p></html>'''
    path = ROOT / 'report-round89.html'
    path.write_text(report, encoding='utf-8')

    class LinkCheck(HTMLParser):
        def handle_starttag(self, tag, attrs):
            for name, value in attrs:
                if name in ['src', 'href']:
                    assert (ROOT / unquote(value)).exists(), value
    LinkCheck().feed(report)
    assert verification['current_lyric_nodes'] == 1142 and verification['selected_rows_all_pass'] is False
    print(str(path))


if __name__ == '__main__':
    main()
