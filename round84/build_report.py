"""Document the source-proved delayed-part clef repair and remaining limits."""
import hashlib
import html
import json
import shutil
import xml.etree.ElementTree as E
from pathlib import Path
from urllib.parse import quote

from PIL import Image

R=Path(__file__).resolve().parent;ROOT=R.parent
load=lambda p:json.loads(p.read_text(encoding='utf-8'))
esc=lambda s:html.escape(str(s))
link=lambda p,t:f'<a href="{quote(Path(p).relative_to(ROOT).as_posix())}">{esc(t)}</a>'
img=lambda p,t:f'<img loading="lazy" src="{quote(Path(p).relative_to(ROOT).as_posix())}" alt="{esc(t)}">'
cohort=load(R/'final-candidates-v3/results.json')
timing=load(R/'import-timing-v6/results.json')
names=dict(taohua='三月桃花心中开',chishui='四渡赤水出奇兵',yingshanhong='映山红',jiewo='借我 SATB')
assets=R/'report-assets-v1';assets.mkdir(exist_ok=False)
for row in cohort['pages']:
    if not row['changes']:continue
    folder=f'{row["work"]}/page-{row["page"]:02}'
    source=Image.open(ROOT/'round72/pages'/folder/'source.png')
    source.thumbnail((1000,1500))
    source.save(assets/f'{row["work"]}-{row["page"]:02}-source.png')

body=['<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>延后加入声部的谱号修复 · Round84</title>',
'''<style>
*{box-sizing:border-box}body{max-width:1250px;margin:auto;padding:32px 24px 80px;background:#f6f6f2;color:#242a25;font:16px/1.8 system-ui,"Microsoft YaHei",sans-serif}h1{font-size:30px;line-height:1.4}h2{font-size:23px;margin:0 0 15px}section,article{margin:24px 0;padding:24px;background:white;border:1px solid #ddd;border-radius:10px}p{margin:12px 0}a{color:#245a3c;overflow-wrap:anywhere}img{display:block;max-width:100%;height:auto;background:white;border:1px solid #ddd}.compare{display:grid;grid-template-columns:1fr 1fr;gap:16px}figure{margin:16px 0;min-width:0}figcaption,.sub{font-size:14px;color:#535d54}table{border-collapse:collapse;width:100%;font-size:15px}th,td{padding:10px;text-align:left;border-bottom:1px solid #ddd;vertical-align:top}.scroll{overflow:auto}.good{border-left:4px solid #3b7549;padding-left:14px}.bad{border-left:4px solid #aa5638;padding-left:14px}details{margin:16px 0}summary{cursor:pointer;font-weight:600}.links a{display:inline-block;margin:4px 18px 4px 0}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#f4f4ef;padding:14px;font-size:13px}@media(max-width:700px){body{padding:18px 12px}.compare{grid-template-columns:1fr}section,article{padding:16px}h1{font-size:25px}}
</style>''',
'<h1>确实漏了谱号：声部延后加入时的导出缺陷已修复</h1><p>2026-11-25 · 四份乐谱 28 页同规则重跑 · 修复 7 页的 7 个延后加入声部。</p>',
'<section><p class="good"><strong>截图对应《四渡赤水》第 4 页。原谱男声以 F4 低音谱号加入，模型也已读到 F4；但原始导出只在第 5 个本地小节写了谱号，第一小节没有初始定义。实际导入的男声 staffDef 因而没有 clef，后续整条谱表也漏画低音谱号。</strong></p><p>这项缺陷来自已有首轮写出器，在此前候选中一直保留；之前的局部音符检查未覆盖“延后加入声部的初始定义”，也未检查导入后的全部 staffDef。用户指出的缺陷成立。</p><p>现在先用原图实际谱号 glyph＋源小节高置信谱号读数交叉确认，再为开头隐藏的静默声部建立完整谱号、调号、拍号和明确静默时长，保留原谱进入处的属性。没有更改既有音符、音高、时值或歌词。</p><p class="bad">这项修复通过，不代表四份谱已经逐音逐字完美。完整歌词、其他漏音、跨页身份与自由华彩目标仍在进行。三张新截图的另外一轮测试仍单独保留。</p><div class="links">'+link(ROOT/'report-round83.html','三张新图片测试')+link(R/'final-candidates-v3/results.json','28 页候选与源证据')+link(R/'import-timing-v6/results.json','实际导入与 MIDI 结果')+'</div></section>',
'<section><h2>7 处同类缺陷及修复结果</h2><div class="scroll"><table><thead><tr><th>作品 / 原页</th><th>声部</th><th>本地进入小节</th><th>谱号</th><th>Music21 进入时间<br>修复前 → 修复后</th></tr></thead><tbody>']
for row in cohort['pages']:
    for c in row['changes']:
        t=next(t for t in timing['entries']if(t['work'],t['page'],t['part'])==(row['work'],row['page'],c['part']))
        body.append(f'<tr><td>{names[row["work"]]} / {row["page"]}</td><td>{c["part"]}</td><td>{c["first_source_measure"]}</td><td>{esc(", ".join(e["clef_reading"]["v"]for e in c["source_evidence"]))}</td><td>{t["before_music21_entry_quarters"]} → {t["after_music21_entry_quarters"]}</td></tr>')
body.append('</tbody></table></div><p class="sub">时间单位为四分音符；进入指源谱该声部开始显示的小节，不一定立刻唱出第一个音。有些导入器会为旧空小节隐式生成默认 4/4 全小节休止，导致时间不对齐。</p><p>28 页现有 7184 个有音高节点、1213 个歌词节点保持；7 页补齐源证据支持的初始属性，21 页 XML 字节不变。28 页 MusicXML XSD 均通过，实际导入的全部 staffDef 均有谱号。7 页完整文件经 Music21 导入，已有书写音符的音高、时值和小节内起点保持，7 个声部进入时间均与现有实际小节列一致。</p></section>')

for row in sorted([r for r in cohort['pages']if r['changes']],key=lambda r:(0 if(r['work'],r['page'])==('chishui',4)else 1,r['work'],r['page'])):
    folder=f'{row["work"]}/page-{row["page"]:02}';key=f'{row["work"]}-{row["page"]}'
    body.append(f'<article id="{key}"><h2>{names[row["work"]]} · 原第{row["page"]}页</h2>')
    if key=='chishui-4':
        body.append('<p class="good">用户截图位置：男声 P2 从本地第 5 小节（原谱标 51）加入，实际低音谱号已恢复。Music21 的进入位置由 16 改为 8 个四分音符，Verovio 此页实际 MIDI 进入位置同为 8。</p>')
    body.append('<div class="links">'+link(Path(row['candidate']),'修复后 MusicXML')+link(R/'final-render-v3'/folder/'after/imported.mei','导入后保留可见性的 MEI')+link(Path(row['candidate']).parent/'audit.json','源谱号与修改证据')+'</div>')
    body.append('<div class="compare"><figure>'+img(R/'final-render-v3'/folder/'before/layout-01.png','修复前实际重排')+'<figcaption>修复前：实际旧候选重排。缺少初始谱号的声部会出现没有谱号的五线谱。</figcaption></figure><figure>'+img(R/'final-render-v3'/folder/'after/layout-01.png','修复后实际重排')+'<figcaption>修复后：实际新候选重排。原谱没有该声部时隐藏谱线；进入后按实际源谱号显示。页/行位置可因重排变化。</figcaption></figure></div>')
    body.append('<details><summary>原谱核对</summary>'+img(assets/f'{row["work"]}-{row["page"]:02}-source.png','原谱页')+'</details></article>')

body.append('<section><h2>导入器兼容处理与未通过项</h2><p>MusicXML 已写明 staff-details/print-object=no。所装 Verovio 导入器把首小节 attributes 当作 staffDef 读取后改名，随后读取首小节可见性时看不到原 attributes；后续空小节也没有继承可见性。报告用独立、可审计的 MEI 适配器传递声明的 staff/@visible，并按原系统边界换行。该适配器只改可见性；不更改音符和节奏。其他软件打开 XML 时的隐藏行为取决于其导入实现。</p><p class="bad">实际 MIDI 进入时间检查只通过 4/7。其余《四渡赤水》p1、《映山红》p1、《借我》p1 与现有 XML 小节列不一致，完整播放节奏仍未验收。曾尝试 scoped meter / mSpace 兼容处理，未通过真实 MIDI 回归，已退出当前路径，保留失败代码和日志。不能用“谱号恢复”宣称整曲 MIDI 完美。</p><p>当前 8 项针对性控制通过；另一个新加的前奏 MIDI 控制仍失败并保留。所有失败过程与旧版均在 round84；新结果没有覆盖 round82、round83 或最初预测。</p><div class="links">'+link(R/'source_staff_context.py','通用谱号与静默上下文修复')+link(R/'render_staff_visibility.py','可见性适配器')+link(R/'source-context-controls-final-v1.log','源上下文测试')+link(R/'context-and-render-controls-red-v3.log','MIDI 回归失败记录')+'</div></section>')
body.append('<section><h2>全部 28 页当前候选</h2><div class="links">')
for row in cohort['pages']:
    body.append(link(Path(row['candidate']),f'{names[row["work"]]} p{row["page"]}'))
body.append('</div><p>本轮修复只针对由实际源图证明、并在现有声部规划中明确延后加入的声部。声部规划本身、跨页合并、全部歌词与所有原谱音符仍需要更完整的验收；当前结果继续作为候选。</p></section></html>')
report=ROOT/'report-round84.html';report.write_text('\n'.join(body),encoding='utf-8')
print(report)
