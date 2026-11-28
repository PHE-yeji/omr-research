"""Reviewable source comparisons for the floating-tremolo export repair."""
import html
import json
from pathlib import Path
from urllib.parse import quote

R=Path(__file__).resolve().parent;ROOT=R.parent
load=lambda p:json.loads(p.read_text(encoding='utf-8'))
esc=lambda s:html.escape(str(s))
link=lambda p,label:f'<a href="{quote(Path(p).relative_to(ROOT).as_posix())}">{esc(label)}</a>'
image=lambda p,label:f'<img loading="lazy" src="{quote(Path(p).relative_to(ROOT).as_posix())}" alt="{esc(label)}">'
rows=load(R/'final-candidates-v2/results.json')['pages'];verification=load(R/'checkpoint-verification-v1.json')
old=(ROOT/'report-round84.html').read_text(encoding='utf-8')
style=old[old.index('<style>'):old.index('</style>')+8]
body=['<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>源谱震音记号与导入时轴修复 · Round85</title>',style,
      '<h1>恢复 3 处震音记号，修正一页的累计时轴偏移</h1><p>2026-11-25 · 继续处理通用 OMR 导出问题 · 四份谱 28 页同规则检查。</p>',
      '<section><p class="good"><strong>《四渡赤水》第 1 页两个二分音符之间的三条浮动震音线此前被漏掉。恢复标准双音震音记法后，小节不再被顺序音符撑长；声部实际 MIDI 进入位置从第 24 拍回到第 22 拍，该页 212 个书写事件起点与实际导入时轴一致。</strong></p><p>同一规则还恢复《映山红》第 1 页本地第 9、12 小节两处震音。只在原图有完整平行墨迹、两个实际空心符头与符干、来源身份和局部时序一致时接受。实际空心符头被填实、浮动横线被擦断或擦除的反例拒绝。没有按手抄答案补音或重写音高。</p><p>双音震音的两个二分音符保留二分音符外观，并写入 start/stop、三条震音线及 2:1 的 time-modification；每个序列节点占一个四分音符，总计两拍。原被错误挤出或裁短的写法由原图支持恢复，而非凭小节总拍数凑齐。</p><p class="bad">当前 Verovio 导入和排版能保留震音，但它的 MIDI 仍播放两个顺序音，未展开为交替连奏；本轮 MIDI 验证证明时轴恢复，不证明震音演奏完整。全谱音符、节奏、歌词和跨页合并仍未全部验收。</p><div class="links">'+link(R/'checkpoint-verification-v1.json','当前核验')+link(R/'source_double_tremolo.py','图像与来源约束的修复代码')+link(R/'tremolo-controls-final-v1.log','7 项正反例控制')+link(ROOT/'report-round84.html','上轮谱号修复')+'</div></section>',
      '<section><h2>实际变化</h2><div class="scroll"><table><thead><tr><th>作品 / 原页</th><th>声部 / 本地小节</th><th>源记号</th><th>导出变化</th></tr></thead><tbody>']
names={'chishui':'四渡赤水出奇兵','yingshanhong':'映山红','jiewo':'借我 SATB','taohua':'三月桃花心中开'}
for row in rows:
    for c in row['changes']:
        body.append(f'<tr><td>{names[row["work"]]} / {row["page"]}</td><td>P{c["part"]} · m{c["measure"]}</td><td>两个空心符头间 {c["source_proof"]["strokes"]} 条实际浮动横线</td><td>恢复双音震音和正确时值，移除局部补偿性 backup；音高与歌词保持</td></tr>')
body.append('</tbody></table></div><p>28 页中 2 页改变，26 页 MusicXML 字节保持。6 个音符节点获得震音记法，4 个时值字段和 2 个写法类型字段改变；7184 个有音高节点和 1213 个歌词节点保留。所有页通过 MusicXML XSD，所有已导入 staffDef 保留谱号。</p><p>此前 11 个选定完整声部小节仍通过原参考、完整文件导入与片段 MIDI 控制。这些是开发控制，不是全谱准确率。</p></section>')
for row in rows:
    if not row['changes']:continue
    w=row['work'];folder=f'{w}/page-{row["page"]:02}'
    body.append(f'<article id="{w}-{row["page"]}"><h2>{names[w]} · 原第{row["page"]}页</h2>')
    body.append('<div class="links">'+link(Path(row['candidate']),'当前 MusicXML')+link(R/'final-render-v2'/folder/'imported.mei','实际导入 MEI')+link(Path(row['candidate']).parent/'audit.json','完整墨迹及修改来源')+link(R/f'actual-midi-v1/{w}-p1.mid','实际播放器 MIDI（震音未展开）')+'</div>')
    body.append('<div class="compare"><figure>'+image(ROOT/'round84/final-render-v3'/folder/'after/layout-01.png','修复前谱面')+'<figcaption>修复前：浮动震音记号缺失，长音被顺序写出。</figcaption></figure><figure>'+image(R/'final-render-v2'/folder/'layout-01.png','修复后谱面')+'<figcaption>修复后：实际源图支持的震音以正确的双音形式导出。</figcaption></figure></div>')
    body.append('<details><summary>原谱核对</summary>'+image(R/f'{w}-p1-source.png','原谱页')+'</details></article>')
body.append('<section><h2>排除的假设与仍未完成的部分</h2><p>延长记号曾是另两页时轴差异的候选解释；诊断副本去掉延长记号后，进入位置完全不变，因此该假设被排除。实际候选中所有延长记号均保留。不能把这两页的偏移解释为已经验证的自由延长。</p><p>《映山红》p1：第 8 小节同一声部的重叠二分音符，MusicXML 用 backup 表示同时开始，Verovio 却顺序导入，已从源 ID 追到多出的两拍；其第 10、11 小节还有未满足现有空心/符干证据门槛的震音候选，当前没有强行恢复。《借我》p1：同一声部中的重叠全音符、单独连音及不足一拍的补偿空白导致累计时轴差，已保留逐事件 ID 诊断，尚未修复。下一步需要核对实际和弦/声部与完整源写法，不能全局合并同拍音符。</p><p>仍未完成：四份 PDF 全部音符和节奏、中文歌词/声部/多段歌词/一字多音、跨页身份与整本合并；原自由华彩 51/51 与未知连音；真正可复用的新 PDF 单命令流程。Round83 三张新图中的 homr XML 结构、临时升降号、符梁与反复问题也未在本轮修复。</p><div class="links">'+link(R/'fermata-hypothesis-rejected-v1.json','延长记号假设排除实验')+link(R/'import-diagnostic-v2-chishui/diagnosis.json','四渡赤水逐事件时轴')+link(R/'import-diagnostic-v2-yingshanhong/diagnosis.json','映山红逐事件时轴')+link(R/'import-diagnostic-v2-jiewo/diagnosis.json','借我逐事件时轴')+link(R/'previous-source-bars-import-midi-v1/results.json','11 个旧控制小节')+'</div></section>')
body.append('<section><h2>全部 28 页当前候选</h2><div class="links">')
for row in rows:body.append(link(Path(row['candidate']),f'{names[row["work"]]} p{row["page"]}'))
body.append('</div><p>所有原图、原始预测、上轮文件、失败控制和未采用的假设均保留。推理不读取手抄参考；已恢复的源记号不代表其所在整页已完美。</p></section></html>')
path=ROOT/'report-round85.html';path.write_text('\n'.join(body),encoding='utf-8');print(path)
