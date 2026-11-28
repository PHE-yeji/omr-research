"""Publish exact whole-bar measured rhythm repair and preserve prior failures."""
import json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round17';load=lambda p:json.loads((ROOT/p).read_text())
v=load('round17/final-verification.json');assert v['exact_native_notes']==60 and v['op53_selected_checks']==51 and v['op53_native_cadenza_notes']==242
for name in ['report.html','evaluation-summary.json']:
    previous=ROOT/name.replace('.html','-round16.html').replace('.json','-round16.json')
    if not previous.exists():shutil.copy2(ROOT/name,previous)
summary={'round':17,'date':'2026-11-11','general_goal_complete':False,'verification':v,
 'whole_measured_bar60_evaluation':load('round17/op27-full-entry/evaluation60.json'),'whole_measured_bar60_native':load('round17/op27-native60-final/results.json'),
 'regression':load('round17/prior-regression-verification.json'),'op53':load('round17/op53-evaluation.json'),'op53_native':load('round17/op53-native/results.json'),
 'prior_round16':load('evaluation-summary-round16.json'),'performance_seconds':None,'scope':'Development measured bar52 complete RH48/LH12, no whole-score certification'}
(ROOT/'evaluation-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
page='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>通用乐谱识别实测 · 第十七轮</title>
<style>body{max-width:1140px;margin:40px auto;padding:0 24px;font:17px/1.75 system-ui;color:#243344;background:#f5f7fa}section{background:white;padding:25px;margin:24px 0;border-radius:14px}h1,h2{line-height:1.35}img{max-width:100%;height:auto}table{border-collapse:collapse;width:100%}td,th{padding:12px;text-align:left;border-bottom:1px solid #ddd}a{color:#075aaf}pre{white-space:pre-wrap;background:#eef1f6;padding:15px}.limit{color:#89421e}</style>
<h1>修复有量48连音误判：两手完整60音通过</h1><p>第十七轮 · 2026-11-11 · 当前仍是有适用条件的实验识别流程，通用目标未完成。</p>
<section><h2>最新实际结果</h2><table><tr><th>范围</th><th>结果</th><th>说明</th></tr>
<tr><td>Op.27谱上第52小节</td><td>60/60</td><td>右手48音＋左手12音；全部音高、顺序、时值、48:12比例正确，实际独立导入也60/60</td></tr>
<tr><td>原Op.53</td><td>51/51；242/242</td><td>重新逐项检查、四华彩独立导入通过</td></tr>
<tr><td>Op.45三行华彩</td><td>256/256保持</td><td>实际入口复跑输出与上一轮逐字节相同</td></tr>
<tr><td>旧谱33页</td><td>33/33逐字节相同</td><td>本轮重建回归完成，XSD全部通过</td></tr></table>
<p><a href="round17/op27-full-entry/source-document-meter/page-05.musicxml">Op.27第5页当前MusicXML</a> · <a href="round17/op27-full-entry/evaluation60.json">60音逐字段核对</a> · <a href="round17/op27-native60-final/results.json">60音实际独立导入</a> · <a href="round17/final-verification.json">完整验收证据</a></p>
<p class="limit">这是已知开发样本修复，不是新未见谱成绩。整第5页未认证；局部m2/m11仍有未解决的节奏问题。</p></section>
<section><h2>问题与可复用修正</h2><p>原逻辑遇到长串音符及模型时长溢出便可能标自由华彩。这一小节其实明确印有48连音，旧数字读取器只认单位数，把48拆成4；模型右手还漏4音，并把左手12音起点拉长。用自由记谱会掩盖真实节奏错误。</p><p>新的<code>tuplet_numbers.py</code>独立读取相邻数字再组合，不用预期音符数决定数字。<code>parallel_source_tuplets.py</code>重新核对每个实际音头、符干、两层梁和完整声部范围。右手实际48音、左手实际12个普通十六分音符与整小节时长共同确定48:12；两手一起重建起音，不保留模型已损坏的伴奏时间线。已证明的有量方案优先于自由片段猜测。</p><p>初版节奏修好但只有56/60：实际指法数字2被宽窗口CNN误判为重升号，错误传播到后续同音。放大源图后确认是指法而不是音头。<code>fingering_competitor.py</code>用通用字体在实际像素尺寸重新绘制数字，与变音形状竞争，并要求它位于另一实际音头上方。完整字形窗口避免原裁剪边界切掉数字左笔画；此前真实重升号通过保留测试。</p>
<img src="round17/op27-native60-final/bar52.png" alt="独立导入的完整60音：6/8，右手48连音与左手12个普通音同时结束">
<p>两手均在3个四分音符单位处结束。输出保留6/8和48:12，不再标为自由华彩。独立摘录为阅读显示谱号，不代表原版全部排版／指法／表情已恢复。</p></section>
<section><h2>实际图像反证和回归</h2><p>多位数／双手重建13项通过：擦4或8撤回比例；改变缓存音数仍读48但拒绝不一致；分别擦去编号手或伴奏手的音头、符干、梁均拒绝重建；平移后比例保持。指法4项通过，另整条重建擦除指法后音高保持正确，真实重升号不被撤销。旧长梁14项、Op.45的11项源图控制也在当前代码重跑通过。</p><p>完整六页PDF入口已运行，最终输出经过来源哈希验证及跨页6/8修复。与第16轮相比，音乐事件只改变第5页局部第3小节；另外五页及该页其他小节保持。保留v1/v2的56/60失败、早期误判诊断和所有旧交付包。</p>
<p><a href="round17/parallel-controls-final/results.json">13项双手控制</a> · <a href="round17/fingering-controls-final/results.json">4项指法控制</a> · <a href="round17/fingering-full-control/results.json">完整重建指法反证</a> · <a href="round17/prior-regression-verification.json">33页回归</a></p></section>
<section><h2>剩余范围与复现</h2><p class="limit">Op.27第4页局部m8、第5页局部m2/m11仍未解决。谱号原型未全面接入；复杂复调、跨页八度线、完整连线／力度与新的未见谱仍待验证。原51/242、Op45256及本轮60均是明确范围，不能扩成任意谱零漏音、整谱节奏全对。</p>
<pre>F:/workspace/omr-research/.venv-comparison/Scripts/python.exe run_free_cadenza.py
  --pdf INPUT.pdf --out EMPTY_DIRECTORY
  --glyph-model accidental-cnn/experiment3/model.pt --measured-tuplets
  --source-accidentals --source-clock --short-octaves --local-source-rhythm
  --long-source-beams --source-meter</pre><p>工作目录F:/workspace/omr-research/general-omr。按shell正确续行。source-meter需完整PDF。自由华彩仍不承诺固定演奏时间；源图明确的有量连音保留比例。字体依赖及哈希已记录，Windows字体不随包分发。</p>
<p><a href="round17/REPRODUCE.md">复现说明</a> · <a href="general-omr-round17-measured60-native-tested-20261111.zip">源码和实测证据包</a> · <a href="report-round16.html">上一轮报告</a> · <a href="evaluation-summary.json">机器汇总</a></p></section></html>'''
(ROOT/'report.html').write_text(page,encoding='utf-8')
checkpoint='''## 第十七轮完成检查点（2026-11-11，优先于以下进行中历史）

目标仍active未完成。本轮实质修复Op27 p5 printedbar52/localm3 whole60notes，非全谱。工作目录F:/workspace/omr-research/general-omr。第16轮包和早期失败全部保留。

- 新rhythm/tuplet_numbers.py实际相邻数字2–3位通用字体，不以attackcount读字；覆盖旧单字fragment4，读48。新parallel_source_tuplets.py实际每head/beam/stem重验，完整无rest/grace/chord两手源流，绑定model身份但允许真漏音与唯一剩余源头，modelonsets不用于ratio。48sourceRH+12普通16thLH，meter3quarters=>48:12，每RHduration1/16quarter。两手同时重建，LH不保留坏GroupClock。可靠parallel方案优先于freeoverflow；已有freecontinuation不能由改成measured的父段继续播种。其它partial不泛化硬改。
- 初版v1/v2全部节奏对但56/60，CNN把actual指法2误重升号，4个Cb7变C##7。早期误以为previousheadfragment的猜测被放大像素推翻，unused碰撞文件保存在round17，正式模块已移除。新fingering_competitor.py通用SMuFL/Windows文本字体按actualheight渲染，完整窗口竞争与另一head上方归属，保护真实double_sharp。v3变60/60。当前仅对未被strongshape拥有的double_sharp进行此竞争。
- 实际cached入口round17/op27-page05-v3/page-05/source.candidate.musicxml SHA709082401d0686e87b461940028cbc8e1f19628aea5249e27e2016763d79abef。完整六页入口round17/op27-full-entry，pre-meterp5与v3同SHA，最终source-document-meter/page-05.musicxml恢复6/8。reference/op27-bar52-60-source-checked.json原图+authorly398–409/815–816评估侧，firstactualBb6/LHDb3，相对展开不重复加ottava。whole60 pitch/staff/order/duration/ratio字段全对，native60全对endpoint3。原modelRH44漏4，LH一音D5误F3与坏onsets均重建。
- round17/final-verification.json：与round16六页完整结果相比，仅p5m3音乐变化；其余五页和p5其它小节保持。旧33pages当前重建全byteidentical，原Op53再次51/51+native242，Op45实际入口byteidentical保留256。旧440和普通页通过身份保持。slurwarnings依旧，非全符号认证。
- 13项新parallel source controls+4项fingering controls+fullbuild erasefingering保音乐／true重升号保留；旧14longcontrols+11op45controls当前重跑全通过。生产模块已pin进final_source_controls.py，非只测原型；frozen源码核对。字体hash记录round17/font-dependencies.json，Windows字体不打包。此前prototypecontrols所有失败/[]计划保留。
- 报告/summary/README/ACCEPTANCE更新17轮；round17/REPRODUCE.md；包general-omr-round17-measured60-native-tested-20261111.zip，交付校验round17/delivery-integrity.json（确认存在后才称打包完成）。

剩余：Op27 p4m8（print45多组三连音）、p5m2（print51右18尾段无数字，author4/18但源图不应凭答案固定）、p5m11（print60，部分音符/双手时序）仍未正确。先查明确印3的p4m8。谱号读图未全面接入、跨页8va15ma、复杂复调、全谱slur/tie/dynamics与新未见谱。不得markcomplete。

---

'''
for name in ['NEXT.md','README.md','ACCEPTANCE.md']:
    p=ROOT/name;text=p.read_text(encoding='utf-8')
    if '## 第十七轮完成检查点'not in text:p.write_text(checkpoint+text,encoding='utf-8')
(OUT/'REPRODUCE.md').write_text('''# 第十七轮复现

工作目录F:/workspace/omr-research/general-omr，Python ../.venv-comparison/Scripts/python.exe。

```powershell
& ../.venv-comparison/Scripts/python.exe run_free_cadenza.py --pdf round8/new-work/chopin-nocturne-op27-no2.pdf --out NEW_EMPTY_DIRECTORY --glyph-model accidental-cnn/experiment3/model.pt --measured-tuplets --source-accidentals --source-clock --short-octaves --local-source-rhythm --long-source-beams --source-meter
```

最终文件见manifest.pages[].candidate。独立读入：round17/verify_native60.py --candidate OUTPUT_PAGE5 --out NEW_DIRECTORY。逐音字段评估：round17/evaluate60.py --candidate OUTPUT_PAGE5 --out NEW_JSON。这两者读取评估参考；识别程序不读取。

第5页同图缓存复跑可用--case round16/op27-full-entry-final/baseline/page-05 --masks round16/op27-full-entry-final/page-05/masks，去掉--pdf及--source-meter，保留其他开关；单页无法自己知道首面6/8，上下文修正需完整PDF。

生产图像反证脚本round17/final_source_controls.py、fingering_full_control.py；旧控制prior_controls.py；复跑前将输出目录改为新空目录以保留历史。所有开发失败、原始PDF与作者源码保持。字体依赖font-dependencies.json，Windows字体未分发。已有Python模型环境仍是运行前提，非独立安装包。

核准范围仅printedbar52完整60音；p4m8及p5m2/m11未修，不能宣称整谱全对。自由华彩无固定演奏秒数，明确有量连音保留48:12。
''',encoding='utf-8')
print(json.dumps({'round':17,'native_notes':60,'prior33_byte_identical':True,'general_goal_complete':False}))
