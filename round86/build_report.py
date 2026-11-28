"""Publish the displaced whole-second source audit without claiming perfection."""
import html
import json
from pathlib import Path
from urllib.parse import quote

R=Path(__file__).resolve().parent;ROOT=R.parent
load=lambda p:json.loads(p.read_text(encoding='utf-8'))
esc=lambda v:html.escape(str(v))
link=lambda p,t:f'<a href="{quote(Path(p).relative_to(ROOT).as_posix())}">{esc(t)}</a>'
image=lambda p,t:f'<img loading="lazy" src="{quote(Path(p).relative_to(ROOT).as_posix())}" alt="{esc(t)}">'
old=(ROOT/'report-round84.html').read_text(encoding='utf-8');style=old[old.index('<style>'):old.index('</style>')+8]
rows=load(R/'final-candidates-v3/results.json')['pages']
body=['<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>错位全音符和弦的归属与漏音修复 · Round86</title>',style,
      '<h1>修复错位全音符和弦，恢复被裁掉的一个成员</h1><p>2026-11-25 · 原 28 页与 4 个新图片输入共 32 次原写出器回放 · 新图像目录完整重跑验证。</p>',
      '<section><p class="good"><strong>《借我》第 1 页的 B♮4/C5 全音符二度和弦此前被顺序导入，平白增加了 4 拍；现在按原谱同时发声。第 7 页另一个 D♭5/E♭5 二度和弦的 E♭5 曾被裁掉，现在根据原图与原符号身份恢复。</strong></p><p>两处根因相同：原写出器只在 1.5 个谱间距内寻找和弦根音，而相邻音级的全音符为避让而左右错开。实际距离约 1.8 和 1.7 个谱间距，成员归属因此丢失。一处留下“backup＋同声部顺序节点”，另一处被严格小节边界裁掉。</p><p>修复先验证原图两个完整无符干全音符、闭合白腔、通用字体 whole/half/filled 分类竞争、实测五线、相邻音级与 raw 同拍同声部，再只为这对有证据的符号扩大原写出器匹配。没有全局放宽距离、改检测坐标或把任意同拍音符合并。</p><p>原 7184 个音高节点的内容、时值、小节内起点、voice/staff 和 1213 个歌词节点保持；现 7185 个有音高节点。新增成员来自原模型符号 102 的实际全音符，明确记录为“新写出器恢复后才发出”，不冒称旧导出中已存在。</p><p class="bad">当前只证明两处局部修复。《借我》第 1 页其余时序偏差和《映山红》的相反符干/共享符头问题仍未修复；四本全部音符、歌词、跨页与华彩目标继续保持未完成。</p><div class="links">'+link(R/'checkpoint-verification-v1.json','当前核验')+link(R/'all-controls-final-v5.log','12 项正反例控制')+link(R/'source-bars-import-midi-v2/results.json','13 个完整源小节控制')+link(ROOT/'report-round84.html','之前的低音谱号修复')+'</div></section>',
      '<section><h2>两处实际修改</h2><div class="scroll"><table><thead><tr><th>位置</th><th>原图</th><th>此前输出</th><th>当前输出</th></tr></thead><tbody><tr><td>借我 p1，钢琴下谱表本地 m3</td><td>B♮4/C5 同时的两个全音符</td><td>XML 用 backup 表示同拍，但无 chord 标记；导入后顺序成 8 拍</td><td>两个现有节点组成 4 拍和弦；音高/时值/原始小节内起点保持</td></tr><tr><td>借我 p7，上声部本地 m5</td><td>D♭5/E♭5 同时的两个全音符</td><td>只输出 D♭5，E♭5 被推后并裁掉</td><td>保留 D♭5 与原“啦”歌词，新增实际 E♭5 和弦成员</td></tr></tbody></table></div><p>28 页中 2 页改变，26 页 XML 字节不变。全部 28 页 XSD 及导入后谱号定义通过。32 个原写出器案例都先精确复现原首轮树，再应用图像约束；只有这 2 页改变，4 个新图输入字节不变。</p><p>新增 2 个完整声部小节后，13 个选定完整小节共 97 个书写事件 / 93 个音，通过独立源参考、Music21 整页导入与实际片段 MIDI 对比。参考是在推理与候选封存后转录，但分析者此前已见过片段，属于非盲开发控制，不能外推为全谱准确率。</p></section>']
for page,sourcecrop,title in [(1,'jiewo-m3-source.png','第 1 页：两个现有全音符恢复同时关系'),(7,'jiewo-p7-second-source.png','第 7 页：恢复被裁掉的 E♭5')]:
    folder=f'jiewo/page-{page:02}';row=next(r for r in rows if r['work']=='jiewo'and r['page']==page)
    body.append(f'<article id="jiewo-{page}"><h2>{title}</h2>')
    body.append('<div class="links">'+link(Path(row['candidate']),'当前 MusicXML')+link(Path(row['candidate']).parent/'audit.json','符号、图像及转移证据')+link(R/'current-ownership-v2'/folder/'provenance.json','当前音符来源身份')+'</div>')
    body.append('<figure>'+image(R/sourcecrop,'原谱局部：两个错位的空心全音符')+'<figcaption>原图局部放大，只裁切/缩放供目视检查；推理使用未修改的完整页图。</figcaption></figure>')
    body.append('<div class="compare"><figure>'+image(ROOT/'round85/final-render-v2'/folder/'layout-01.svg','修复前完整候选重排')+'<figcaption>修复前：实际上一轮候选重排。</figcaption></figure><figure>'+image(R/'final-render-v3'/folder/'layout-01.svg','修复后完整候选重排')+'<figcaption>修复后：实际当前候选重排；其他仍有缺陷的识别内容未按参考改写。</figcaption></figure></div></article>')
body.append('<section><h2>从原图重新运行的局部入口</h2><p>新增 read_image.py：输入页图后，先运行原 copisteria 本地模型并保留第一版 XML，再做图像约束的全音符归属修复。已在新的输出目录从《借我》第 7 页原始图像完整重跑，重新得到同一缺陷并恢复该音；没有读取旧候选历史或手抄参考。这是独立路径复现，不是未见过谱的准确率测试。</p><pre>'+esc('F:/workspace/omr-research/.venv-comparison/Scripts/python.exe -X utf8 round86/read_image.py --image 输入页图.png --out 一个尚不存在的输出目录')+'</pre><p>运行位置为 F:/workspace/omr-research/general-omr。现有本地模型与字体需要保留。这只是全音符二度和弦的局部修复入口，尚不包含完整中文歌词、多页声部合并或自由华彩。</p><div class="links">'+link(R/'read_image.py','图像入口代码')+link(R/'native_whole_seconds.py','原写出器的有证据归属扩展')+link(R/'source_whole_seconds.py','实际全音符和相邻音级证据')+link(R/'checked_whole_transfer.py','新音高转移前的调号一致性约束')+link(R/'fresh-image-run-v1/whole-seconds-audit.json','独立图像重跑审计')+link(R/'native-writer-v2/results.json','32 次原写出器回放')+'</div></section>')
body.append('<section><h2>仍未通过的内容</h2><p>《借我》p1 此处原错误延时已减少 4 拍，但其他早期连音、重叠声部和补偿空白问题仍在。声部首音实际约 51.15 拍，对应现有 XML 小节列应为 52 拍，不能说整页节奏已经正确。</p><p>《映山红》p1 本地 m8 的空心音符存在相反方向的真实符干，部分符头可能同时属于两个 stem role。本轮未把它们强行并成一个和弦，原图、实际符干路径和未决状态保留在 opposite-stem-review-v1.json。</p><p>原任务仍包括四本全部音符与节奏、中文歌词/声部/多段歌词/一字多音、跨页身份和整本合并；原自由华彩 51/51、未知连音；真正完整的新 PDF 一键流程。Round83 三张图的 homr XML 结构、临时升降号、符梁与反复问题，以及播放器的震音展开，也仍未全部完成。</p><div class="links">'+link(R/'opposite-stem-review-v1.json','相反符干的未决证据')+link(ROOT/'report-round85.html','上一轮震音修复')+link(ROOT/'report-round83.html','三张新图片测试')+'</div></section>')
names=dict(taohua='三月桃花心中开',chishui='四渡赤水',yingshanhong='映山红',jiewo='借我 SATB')
body.append('<section><h2>全部 28 页当前候选</h2><div class="links">')
for row in rows:body.append(link(Path(row['candidate']),f'{names[row["work"]]} p{row["page"]}'))
body.append('</div><p>所有原图、原始预测、旧版、失败回放和参考均保留。新增音符的来源身份单独组合，未重排旧拥有者列表或用 zip 假定原序号仍对应新节点。</p></section></html>')
path=ROOT/'report-round86.html';path.write_text('\n'.join(body),encoding='utf-8');print(path)
