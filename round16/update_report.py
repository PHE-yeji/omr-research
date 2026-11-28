"""Publish verified document-meter progress without enlarging certification."""
import json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round16'
load=lambda p:json.loads((ROOT/p).read_text())
verification=load('round16/final-verification.json');assert verification['actual_complete_pdf_pages']==6 and verification['new_document_meter_controls']==11
for name in ['report.html','evaluation-summary.json']:
    previous=ROOT/name.replace('.html','-round15.html').replace('.json','-round15.json')
    if not previous.exists():shutil.copy2(ROOT/name,previous)
prior=load('evaluation-summary-round15.json')
summary={'round':16,'date':'2026-11-11','general_goal_complete':False,'source_meter_verification':verification,
         'native_measured_tuplets':load('round16/op27-full-native-final/results.json'),
         'document_meter_controls':load('round16/document-meter-controls-final/results.json'),
         'clef_meter_source_controls':load('round16/source-context-controls-v2/results.json'),
         'other_score_meter_probes':load('round16/other-score-meters/results.json'),
         'retained_round15':prior,'known_limits':['Numeric meter only, single digit numerator and denominators2/4/8; absence of detected changes remains inferred',
         'Clef prototype accepts9/16 model-located probes, not integrated','Op27 pages4/5 still have unequal voice placeholder endpoints before/after meter repair; whole score not certified',
         'Cross-page octave lines, arbitrary polyphony, slurs/ties/dynamics and fresh unseen-score validation remain'],
         'performance_seconds':None,'automatic_publication_approved':False}
(ROOT/'evaluation-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
links=' · '.join(f'<a href="round16/op27-full-entry-final/source-document-meter/page-{i:02}.musicxml">第{i}页</a>'for i in range(1,7))
page='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>通用乐谱识别实测 · 第十六轮</title>
<style>body{max-width:1120px;margin:40px auto;padding:0 24px;font:17px/1.75 system-ui;color:#243344;background:#f5f7fa}section{background:white;padding:25px;margin:24px 0;border-radius:14px}h1,h2{line-height:1.35}img{max-width:100%;height:auto}table{border-collapse:collapse;width:100%}td,th{padding:12px;text-align:left;border-bottom:1px solid #ddd}a{color:#075aaf}pre{white-space:pre-wrap;background:#eef1f6;padding:15px}.limit{color:#89421e}</style>
<h1>可复用识别进展：华彩保持，修复跨页数字拍号</h1><p>第十六轮 · 2026-11-11 · 通用目标仍在进行，当前不承诺任意谱零错误。</p>
<section><h2>已验证的结果</h2><table><tr><th>样本／范围</th><th>结果</th><th>验证边界</th></tr>
<tr><td>原 Op.53</td><td>51/51，四段华彩242/242</td><td>保留上一轮逐音／独立导入证据；原识别模块未改</td></tr>
<tr><td>Op.45 三行华彩</td><td>256/256</td><td>当前入口复跑输出逐字节相同；这是开发样本，非新盲测</td></tr>
<tr><td>Op.27 完整六页入口</td><td>8处推断拍号改为6/8</td><td>所有note/rest事件保持；末页已核准七连音28/28独立导入，7:6保留</td></tr>
<tr><td>新增控制</td><td>文档11/11，源图9/9</td><td>实际数字／谱号擦除、平移、缺页、不同总长和错误系统位置</td></tr></table>
<p><a href="round16/final-verification.json">本轮核验</a> · <a href="round16/op27-full-entry-final/manifest.json">完整PDF真实入口</a> · <a href="round16/op27-full-native-final/results.json">28音独立导入</a> · <a href="report-round15.html">上一轮256音与33页回归详情</a></p></section>
<section><h2>这次解决了哪类错误</h2><p>Op.27第六页没有重复印拍号，模型也没有拍号token。原生成器按小节总长度补出3/4，丢失从第一页延续的6/8。新的字形读取器在首面实际图像上分离上下数字、匹配通用音乐字体，再验证五线谱内的位置；不从时值反推分子。</p><p>可选<code>--source-meter</code>要求完整PDF的全部页，从首面传递数字拍号上下文。原PDF哈希、页数、各页图像身份都核验；缺页或混入其他文档拒绝处理。未确认的拍号token、页中改变或可疑半个字形会停止继承。只替换总时长相同的推断拍号，不改任何音符／休止符时值。</p><p>实际完整六页入口已跑通，5个后续页共8处3/4改6/8，包括自由片段后隐藏的拍号恢复。最终末页与之前缓存重建再做文档修正的输出逐字节一致。图中只展示独立核准的右手28音，左手在这个评估摘录中移除。</p>
<img src="round16/op27-full-native/septuplets.png" alt="6/8拍号与两个7比6七连音组，独立核准28音">
<p>六页候选：LINKS</p><p class="limit">没有检测出改变仍是推断，不是不存在改变的证明。数字读取目前只支持单位数分子和2/4/8分母；复合／相加拍号、C与划线C尚不支持。所有输出仍保留复核标记。</p></section>
<section><h2>反证与其他谱</h2><p>保留旧模型token及MusicXML，擦去首面实际数字6后，后续页不再自动改为6/8；擦掉数字8也撤回该拍号。平移后数字判断保持。缺少中间页、图像身份不符或总长不同均拒绝自动套用；后来系统恰好同x的拍号token不能误当首面拍号。</p><p>另外使用未改规则检查四页旧谱：《悲怆》上下谱表均读出2/4并目视核对；舒伯特、莫扎特及《月光》这些页未产生可接受的数字拍号结果，保留原结果。这是旧谱上的适用范围测试，不是四份新盲测成功。</p><p><a href="round16/document-meter-controls-final/results.json">11项文档控制</a> · <a href="round16/source-context-controls-v2/results.json">9项源图控制</a> · <a href="round16/other-score-meters/results.json">其他谱的真实结果</a></p></section>
<section><h2>仍然没有解决的部分</h2><p>谱号原型已能拒绝被擦掉的实际高音谱号，解决了旧反证中暴露的一个依赖缺口；但16个模型定位探针中只有9个通过接受门槛。部分字体／扫描变形仍拒绝，原型还没有接入正式音高重建。探针最佳类别与模型相同不等于独立真值认证。</p><p class="limit">Op.27第4、5页在拍号修复前后仍有自由片段声部占位终点不齐，整页音符和节奏未认证。还需跨页8va/15ma、任意复调、全谱连线／力度和新的未见谱验证。不能把拍号恢复或28音通过写成全六页全对。</p><p>此前Op.45旧216/256评估中多加八度的错误已保留透明更正：原未改候选正确为225本地／224独立导入；识别修复后才是256。<a href="report-round15.html">详见上一轮说明与原始证据</a>。</p></section>
<section><h2>复现</h2><pre>F:/workspace/omr-research/.venv-comparison/Scripts/python.exe run_free_cadenza.py
  --pdf INPUT.pdf --out EMPTY_DIRECTORY
  --glyph-model accidental-cnn/experiment3/model.pt --measured-tuplets
  --source-accidentals --source-clock --short-octaves --local-source-rhythm
  --long-source-beams --source-meter</pre><p>按shell规则续行；<code>--source-meter</code>仅用于完整PDF，不能带页码筛选。最终文件路径以manifest中的candidate为准，拍号前的候选单独保留。自由华彩仍无固定演奏时长，有量连音保留实际比例。</p>
<p><a href="round16/REPRODUCE.md">复现说明</a> · <a href="round16/COMMUNITY.md">社区问题与本地诊断</a> · <a href="general-omr-round16-source-meter-op27-28-tested-20261111.zip">源码与证据包</a> · <a href="evaluation-summary.json">完整机器结果</a></p></section></html>'''.replace('LINKS',links)
(ROOT/'report.html').write_text(page,encoding='utf-8')
checkpoint='''## 第十六轮检查点（2026-11-11，优先于以下历史）

本轮有实质进展，goalactive未完成。实际项目F:/workspace/omr-research/general-omr；旧cwd Audiveris未改。完整PDF入口／模型／控制均终态，无推理待重启。

- Op27原6/8被写3/4具体原因：第6页没timeSignaturetoken，generator按总长默认分母4；本地已包含社区#161相关attributes/time修复，不能重复套issue175当新解。首次补跑p1与p2–5，后完整六页入口两轮均实跑。source_meter_glyphs独立实际上下数字与staffgeometry读首6/8；model值/参考不参与。
- 新rhythm/source_meter_context.py＋source_meter_glyphs.py；入口--source-meter仅完整--pdf且不允许--pages。校验原PDF SHA/完整页数/每页图像/同文档，首面实际拍号传递到连续后页；检测未确认token/中途改变/强半字形则停止。tokens同x不同系统不能误配，要求y也接近actualglyph。只等总长替换，不改note/rest。数字支持单位数分子及2/4/8分母，C/cut/additive/multidigit未实现；absence并非证明，无automaticpublication。
- 最终实际入口round16/op27-full-entry-final。manifest candidates指向source-document-meter/page-XX.musicxml，原pre-meter均保留。六页8处3/4→6/8，所有note/rest事件保持。p6SHAf2db6f816f5e001dc8edbbe80eb9c73a426ed37613b852c83d00c8b57ec6113f与缓存文档修正v1相同。实际native-final右手28/28，written3/14，ratio7:6保留；不认证其他音。p4、p5修复前后仍placeholdervoiceendpointsfalse！新目标应调查整页声部/自由片段误判。
- round16/document-meter-controls-final11/11：实际erase6后旧tokens不改且跨页不修；缺页/变长/图像身份拒绝；后来系统同x token拒绝首面匹配。source-context-controls-v2九项全部通过：erase6/8、平移、原rhapsody真G2及旧eraseclef失败现在prototype拒绝、noteink拒绝。旧v1/早期输出保留。
- source meter其它四旧谱测试：Pathetique上下2/4接受且实际图核对；Schubert/Mozart/Moonlight无accepted，不能声称全支持。round16/other-score-meters。
- round16/clef_reader.py原型SMuFLG/C/F实际shape+staffanchor，v2多尺寸宽比，16探针9accepted7refuse；argmax同model不是独立truth。旧eraseclefactual反证通过，但没接正式recognition。需继续字体/损坏扫描/换谱号实际音高重建，不得只将不确定判拒绝当全面修复。
- 新入口关闭source-meter时Op45真实cached-run输出SHA9b174b...与round15完全同，保留256native证据。round15所有旧recognitionmodules未改，原33页、440、Op53 51/242、四普通页验证保留；只原run_free_cadenza入口增开关/后pass及新增2module。round16/final-verification.json验证当前完整源码frozen与最终入口、notesunchanged及knownlimits。
- 报告/README/NEXT/ACCEPTANCE已16轮，round15报告/summary/zip保留，round16/REPRODUCE.md和COMMUNITY.md。包general-omr-round16-source-meter-op27-28-tested-20261111.zip，交付校验round16/delivery-integrity.json（确认文件存在再称打包完成）。

下一步：当前整谱Op27 p4/p5 voiceendpointsfalse；谱号prototype未整合与覆盖不足；数字拍号复杂类型；跨页8va15ma；全谱slur/tie/dynamics和新未见华彩。51/242/256/28均明确片段范围，不得markcomplete。

---

'''
for name in ['NEXT.md','README.md','ACCEPTANCE.md']:
    p=ROOT/name;old=p.read_text(encoding='utf-8')
    if '## 第十六轮检查点'not in old:p.write_text(checkpoint+old,encoding='utf-8')
(OUT/'REPRODUCE.md').write_text('''# 第十六轮复现

工作目录F:/workspace/omr-research/general-omr，Python ../.venv-comparison/Scripts/python.exe。

```powershell
& ../.venv-comparison/Scripts/python.exe run_free_cadenza.py --pdf round8/new-work/chopin-nocturne-op27-no2.pdf --out NEW_EMPTY_DIRECTORY --glyph-model accidental-cnn/experiment3/model.pt --measured-tuplets --source-accidentals --source-clock --short-octaves --local-source-rhythm --long-source-beams --source-meter
```

只有完整PDF可使用source-meter；最终文件见manifest.pages[].candidate。原拍号前候选保留，文档后处理不改变音符／休止符事件。不存在改变只作为推断，输出尚需复核。

既有同文档六页缓存也可用 rhythm/source_meter_context.py --pages round16/op27-document-pages.json --out NEW_EMPTY_DIRECTORY。列表必须完整有序，原PDF／图像身份均校验。

round16/verify_meter_septuplets.py --candidate OUTPUT_PAGE6 --out NEW_DIRECTORY独立读入验证28音及7:6。round16/document_meter_controls.py --out NEW_DIRECTORY验证11项控制；round16/check_source_context.py --out NEW_DIRECTORY验证9项原型控制。勿覆盖原证据。

已知限制：数字拍号类型有限；正式重建未接谱号原型；Op27第4、5页仍有占位声部终点不齐，整页／整谱未认证；自由华彩不宣称固定演奏时长。新包保留上一轮完整证据，不是独立安装程序。
''',encoding='utf-8')
print(json.dumps({'round':16,'op27_complete_input_pages':6,'source_checked_native_notes':28,'document_controls':11,'source_controls':9,'general_goal_complete':False}))
