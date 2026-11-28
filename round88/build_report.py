"""Write a focused evidence report; the full-cohort report stays unchanged."""
import html
import json
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
load = lambda p: json.loads(p.read_text(encoding='utf-8'))


def asset(path):
    return quote(Path(path).relative_to(ROOT).as_posix())


def main():
    cohort = load(ROOT / 'round88/replay32-v1/results.json')
    pitches = load(ROOT / 'round88/five-source-pitches-v1/results.json')
    verification = load(ROOT / 'round88/checkpoint-verification-v1.json')
    rows = []
    for row in cohort['cases']:
        if row['pitch_transfers']:
            rows.append(f'<tr><td>借我 · 第{row["page"]}页</td><td>{row["pitch_transfers"]}</td><td>通过</td></tr>')
    pitch_rows = []
    for row in pitches['source_notes']:
        before = html.escape(str(row['before']))
        after = html.escape(str(row['after']))
        pitch_rows.append(f'<tr><td>{row["page"]}</td><td>{row["source_symbol"]}</td><td>{before}</td><td>{after}</td><td>通过</td></tr>')
    images = []
    for page in [4, 6]:
        directory = ROOT / f'round88/fresh-jiewo-p{page}-v1/export'
        images.append(f'<figure><a href="{asset(directory / "candidate.musicxml")}">第{page}页新推理 MusicXML（无歌词）</a>'
                      f'<img src="{asset(directory / "layout-01-resvg.png")}" alt="借我第{page}页新推理实际重排">'
                      '<figcaption>原图在新目录独立识别，保留原始首轮预测。此重排用于检查音高纠正；未验收完整节奏与声部。</figcaption></figure>')
    report = f'''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>原图音高纠正接入新图片流程 · 2026-11-25</title>
<style>body{{font:17px/1.7 system-ui,sans-serif;max-width:1100px;margin:32px auto;padding:0 20px;color:#20252b}}h1{{line-height:1.3}}section{{margin:32px 0}}table{{border-collapse:collapse;width:100%;font-size:15px}}th,td{{padding:8px;text-align:left;border-bottom:1px solid #ddd}}img{{display:block;width:100%;height:auto;margin:16px 0}}figure{{margin:32px 0}}figcaption,small{{color:#555}}.notice{{border-left:4px solid #b46014;padding:12px 18px;background:#fff7ed}}a{{color:#1751a3}}.scroll{{overflow:auto}}</style>
<h1>原图音高纠正已接入新图片流程</h1><p>2026-11-25 · 第88轮 · 总目标仍在进行</p>
<p>《借我》第4、6页的原始模型把靠近五线谱的音位读成 -24，写出器因此产生八度 -1。新入口使用独立 homr 分割、原图符头、完整谱号及五条实测谱线确认音位，只转移有来源证据的音高和临时变音字段。</p>
<p class="notice">32个文件通过格式及导入检查，不代表32个样本识别全对。这条新入口的32个原始输出歌词节点数为0；完整歌词处理尚未接入。节奏、声部、震音、反复房号、跨页及华彩目标仍未完成。<a href="report-round86.html">含历史歌词候选的完整28页报告</a>继续保留。</p>
<section><h2>这次验证了什么</h2><ul><li>32个保存的首轮读数均通过 XSD 和实际导入；谱表定义都有谱号。7处延后加入声部的上下文修复保留。</li>
<li>复现229处原图支持的音高纠正，逐来源身份和音高字段与原有方法相同；该数字不是准确率。</li><li>第4、6页从原图重新运行本地模型及独立分割，2个和3个非法八度值均消除。5个原图音高、完整文件导入的对应音高和独立诊断 MIDI 音高检查通过。</li>
<li>27项针对性测试通过，含擦除实际谱号、擦除实际符头和迁移输入目录。5项音高测试在最终依赖限制变更后再次通过。</li><li>不读取历史候选、按作品命名的来源文件或手抄参考。原有时值、起点、声部、谱表、连线及现有歌词节点保持。</li></ul>
<p><a href="round88/README.md">复用命令与范围</a> · <a href="round88/replay32-v1/results.json">32输入结果</a> · <a href="round88/five-source-pitches-v1/results.json">5个原图音高控制</a> · <a href="round88/checkpoint-verification-v1.json">当前核验</a> · <a href="round88/targeted-controls-v1.log">27项测试</a></p></section>
<section><h2>纠正的音高字段</h2><div class="scroll"><table><tr><th>原页</th><th>来源符号</th><th>原始音高（音名、变音、八度）</th><th>纠正后</th><th>源图与导入音高检查</th></tr>{''.join(pitch_rows)}</table></div>
<img src="round88/source-review-five.png" alt="5个非法八度音对应的原图局部"><p>图中只截取原谱用于核对；转录参考仅在推理完成后评估，不参与识别。它们是已见过谱的开发控制，不是未知谱盲测。</p></section>
<section><h2>所有音高纠正分布</h2><table><tr><th>作品及页</th><th>有源证据的字段纠正数</th><th>格式与导入</th></tr>{''.join(rows)}</table><p>其余22个输入没有触发此项音高纠正。所有原始读数和旧版候选保留。</p></section>
<section><h2>从原图独立重跑后的实际输出</h2>{''.join(images)}</section>
<p class="notice">仍有导入器的连线、符梁及动态记号警告，完整声部和时序尚未验收。新输出没有完整歌词，不能替代第86轮含历史歌词候选的28页文件。</p></html>'''
    path = ROOT / 'report-round88.html'
    path.write_text(report, encoding='utf-8')
    from html.parser import HTMLParser
    from urllib.parse import unquote

    class Links(HTMLParser):
        def handle_starttag(self, tag, attrs):
            for name, value in attrs:
                if name in ['href', 'src']:
                    assert (ROOT / unquote(value)).exists(), value
    Links().feed(report)
    assert verification['all32_schema_and_clef_definitions_pass']
    print(str(path))


if __name__ == '__main__':
    main()
