"""Publish the exact source/notation scope, including native grace limits."""
import json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round18';load=lambda p:json.loads((ROOT/p).read_text())
v=load('round18/final-verification.json');assert v['target_written_pitched_roles']==30 and v['native_written_timed_roles']==29 and v['old33_pages_byte_identical']
for name in ['report.html','evaluation-summary.json']:
    previous=ROOT/name.replace('.html','-round17.html').replace('.json','-round17.json')
    if not previous.exists():shutil.copy2(ROOT/name,previous)
summary={'round':18,'date':'2026-11-11','general_goal_complete':False,'verification':v,'target_evaluation':load('round18/op27-full-entry/evaluation30.json'),
 'native_with_grace_limits':load('round18/native-final/results.json'),'regression':load('round18/prior-regression-verification.json'),
 'prior_round17':load('evaluation-summary-round17.json'),'scope':'Known development printedbar45:29 timed pitched roles and1 grace. Written-time verification is distinct from importer grace playback.',
 'remaining':['Op27page5m2/m11 timing','General clef recognition, polyphony, cross-page octave lines, expressive notation','New unseen-score evaluation']}
(ROOT/'evaluation-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
page='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>通用乐谱识别实测 · 第十八轮</title>
<style>body{max-width:1140px;margin:40px auto;padding:0 24px;font:17px/1.75 system-ui;color:#243344;background:#f5f7fa}section{background:white;padding:25px;margin:24px 0;border-radius:14px}h1,h2{line-height:1.35}img{max-width:100%;height:auto}table{border-collapse:collapse;width:100%}td,th{padding:12px;text-align:left;border-bottom:1px solid #ddd}a{color:#075aaf}pre{white-space:pre-wrap;background:#eef1f6;padding:15px}.limit{color:#89421e}</style>
<h1>部分三连音与持续声部：30个记谱音符角色核对通过</h1><p>第十八轮 · 2026-11-11 · 通用目标尚未完成，不承诺任意谱零错误。</p>
<section><h2>本轮实际结果</h2><table><tr><th>范围</th><th>结果</th><th>验证含义</th></tr>
<tr><td>Op.27谱上第45小节</td><td>30/30记谱字段</td><td>28个常规音头＋同音头独立持续声部＋1个装饰音；音高、顺序、时值、3:2及grace核对通过</td></tr>
<tr><td>独立导入</td><td>29个有量声部事件通过</td><td>去装饰音的独立评估副本验证记谱时间；原文件装饰音身份保留，原始播放时间存在下述差异</td></tr>
<tr><td>旧谱33页</td><td>33/33逐字节相同</td><td>当前新增规则实际参与回归</td></tr>
<tr><td>原有片段</td><td>Op.53 51/51、242/242；Op.45 256/256；Op.27第52小节60/60保持</td><td>原Op.53再次核对／独立导入，其余最终文件身份保持</td></tr></table>
<p><a href="round18/op27-full-entry/source-document-meter/page-04.musicxml">第4页当前MusicXML</a> · <a href="round18/op27-full-entry/evaluation30.json">30项记谱核对</a> · <a href="round18/native-final/results.json">独立导入及装饰音差异</a> · <a href="round18/final-verification.json">本轮核验</a></p></section>
<section><h2>修复来源</h2><p>旧音梁候选把实际约0.29的斜率拟合成约0.04，导致同一组三个十六分音符两端被读成八分音符。<code>sloped_stacks.py</code>沿实际墨迹重新拟合两条连续平行梁，拒绝缺一条梁或中间缺墨的假连续；不会把真实混合八分／十六分梁强制变成统一时值。</p><p><code>source_subbeams.py</code>按实际第二层梁的范围识别子组，分开同一一级梁中的普通八分前缀与后三个三连音。五个真实数字3都重新读到。左手指法3对应的整组音数和源分组不满足条件，不被用作三连音比例。</p><p>左手一个实际音头有向上、向下两根符干：短音属于下方音梁，上方无符尾的符干表示独立持续四分音符。<code>shared_up_quarter.py</code>核对两根实际符干、头部墨迹和符尾区域，并允许细连线穿过该区域。新后处理把这个独立声部保留在正确起点，没有将其删掉来凑齐小节。</p>
<img src="round18/native-final/bar45.png" alt="6/8小节：五组三连音、原装饰音和左手持续声部">
<p>完整六页PDF入口已实际跑通；与第17轮相比只改第4页局部第8小节。其余五页及本页其他小节的音乐事件保持，旧错误仍明确列为未解决。</p></section>
<section><h2>装饰音：记谱与播放分别验证</h2><p>原文件实际导入后，装饰音F#5保留。Verovio在生成播放时间时给装饰音分配时长，随后主音F#6从第0拍开始、持续半个四分单位，变成第1/4单位开始、持续1/4。原始播放精确比较是28/29，不能写成原文件29/29播放全对。</p><p>为验证有量记谱，另外生成<strong>只用于评估</strong>的去装饰音副本，独立导入后29个有量事件的音高／起点／时值全部正确；原交付文件未删除装饰音。另从原文件导入的MEI核对装饰音身份。这里不宣称固定装饰音演奏秒数，也不认证全部连线／力度。</p><p><a href="round18/native-v1/results.json">最初保留的播放差异</a> · <a href="round18/native-final/written-time-no-grace-control.musicxml">独立记谱时间评估副本</a></p></section>
<section><h2>实际反证及适用范围</h2><p>7项音梁控制、10项部分连音控制通过，另完整平移37/23像素后音符身份和时值不变。擦掉任意一个真实3，整段有量重建撤回；擦掉上方持续符干、添加粗符尾或擦装饰音头，也不能靠旧模型缓存继续接受。所有测试读取当前生产模块。</p>
<p><a href="round18/stack-controls-production/results.json">7项音梁反证</a> · <a href="round18/partial-controls-production/results.json">10项声部反证</a> · <a href="round18/translation-control/results.json">完整平移</a> · <a href="round18/prior-regression-verification.json">33页回归</a></p>
<p class="limit">这是开发谱修复。Op.27第5页局部m2、m11的节奏仍未解决；谱号全面核准、复杂复调、跨页八度线、全谱表情符号和新未见谱仍待验证。不能据30项或时长对齐宣称整谱全对。</p></section>
<section><h2>复现与交付</h2><pre>F:/workspace/omr-research/.venv-comparison/Scripts/python.exe run_free_cadenza.py
  --pdf INPUT.pdf --out EMPTY_DIRECTORY
  --glyph-model accidental-cnn/experiment3/model.pt --measured-tuplets
  --source-accidentals --source-clock --short-octaves --local-source-rhythm
  --long-source-beams --source-meter</pre><p>按shell正确续行，工作目录F:/workspace/omr-research/general-omr。部分连音后处理在同时开启measured-tuplets及local-source-rhythm时运行；source-meter需完整PDF。最终文件见manifest中的candidate。</p><p><a href="round18/REPRODUCE.md">复现说明</a> · <a href="general-omr-round18-partial30-written-tested-20261111.zip">源码和实测证据包</a> · <a href="report-round17.html">上一轮报告</a> · <a href="evaluation-summary.json">完整机器汇总</a></p></section></html>'''
(ROOT/'report.html').write_text(page,encoding='utf-8')
checkpoint='''## 第十八轮完成检查点（2026-11-11，优先于以下历史）

有实质进展，goalactive未完成。实际项目F:/workspace/omr-research/general-omr。全六页PDF、33页回归、源图controls均终态；确认package delivery-integrity再称包已完成。

- 新rhythm/sloped_stacks.py：真实stripe扩大窗口，拟合连续平行rail后重读；p4beam45错误slope.041→actual.291，counts1/2/1→2/2/2。真实mixedbeam22仍1/2/2/2不强行统一。source_subbeams.py按实际第二层rail选后三音，印3定位按真实subspan及outerrail；5组3均读到，前eighth保留。partial_group_plan.py只完整source手、明确至少2组三音实际数字/真实栈/stem/head/unique身份、两手覆盖meter；不从modelonset凑节奏。共享头上stem无flag quarter独立角色，用shared_up_quarter实际两stem/下梁/上flag区薄slur允许；grace实际head+前置身份保留。
- 新partial_group_export/source_partial_groups后pass在--measured-tuples（实际参数--measured-tuplets）+--local-source-rhythm启用；不覆盖已有verifiedmeasured／clock／short／local目标。实际runner-page04-v1源candidateSHA0ca22165c2c049291f56b9302dc56c18c0b787d448cd5eae15a49b548914a94a（原单页3/4，完整source-meter恢复6/8）；输出plan/audit独立记录，原source-events仍prepostfreegraph，不能当最终semantic读取。
- 完整round18/op27-full-entry finalsource-document-meter/page-04.musicxml，printedbar45/localm8完整30roles=28normalheads+1sharedEb3quartervoice+1graceF#5。reference/op27-bar45-30-source-checked.json从原图/作者ly344–357及767–800评估列出。RH firstF#6eighth后5groups3:2，LH12普通16th，Eb3quarteronset1/2。逐字段30/30。保留grace slurwarning，tie/slur/dynamics未认证。
- 独立native-final：原文件MEI graceF#5准确；原未改播放timemap只有28/29timedexact，因为播放器grace占时把首F#6onset0dur1/2变onset1/4dur1/4。报告明确非原播放29/29。另评估copy只去grace验证writtenmeter，29/29timed正确；原deliverable不删grace，不固定grace秒数。native-v1失败保留。每次报告须区分记谱全30与独立记谱control29、原播放28。
- 与round17完整6页只有p4m8音乐变化；其余5页及本页其它measure保持。旧33页当前新增pass实际参与重建，全部byteidentical。原Op53再次51/51+native242，Op45256当前入口byteidentical，第52小节60音p5完整最终byteidentical保持。
- current production pin controls：7stack＋10partial全通过；擦每个digit3、上持续stem、addflag、erasegrace拒绝。完整source/mask/token/head/staff/beam平移37/23所有音符身份/时间保持。production-controls-frozen、translation-control/frozen保存owningSHAs。早期regression脚本变量c错致NameError，prior-regression失败保留，最终prior-regression-final成功。
- 报告summary18轮；旧17快照保留；round18/REPRODUCE.md。包general-omr-round18-partial30-written-tested-20261111.zip，round18/delivery-integrity.json确认后再称完成。原homr/Audiveris不改。

下一步：Op27p5m11真正漏头/beam接点/短长8va/多层梁尚未修，m2未标比例尾段18音真实时间需源证据不能作者答案硬写；谱号全面、crosspage8va15ma、复杂polyphony与新未见谱。通用goal保持active，不能据开发30/60/256/242标complete。

---

'''
for name in ['NEXT.md','README.md','ACCEPTANCE.md']:
    p=ROOT/name;old=p.read_text(encoding='utf-8')
    if '## 第十八轮完成检查点'not in old:p.write_text(checkpoint+old,encoding='utf-8')
(OUT/'REPRODUCE.md').write_text('''# 第十八轮复现

工作目录F:/workspace/omr-research/general-omr。Python ../.venv-comparison/Scripts/python.exe。

```powershell
& ../.venv-comparison/Scripts/python.exe run_free_cadenza.py --pdf round8/new-work/chopin-nocturne-op27-no2.pdf --out NEW_EMPTY_DIRECTORY --glyph-model accidental-cnn/experiment3/model.pt --measured-tuplets --source-accidentals --source-clock --short-octaves --local-source-rhythm --long-source-beams --source-meter
```

最终文件在manifest.pages[].candidate；source-events为源图初始重建，partial-source-groups-plan/audit记录后续有量修正。评估：round18/evaluate30.py --candidate OUTPUT_PAGE4 --out NEW_JSON；独立导入：round18/verify_native30.py --candidate OUTPUT_PAGE4 --out NEW_DIRECTORY。

独立导入保留原grace播放差异：原文件28/29timed精确；另去grace评估副本29/29记谱时间正确，原MEI grace身份准确。交付原文件没有删grace，不宣称固定grace秒数。

本轮18项控制（7+10+1translation）；脚本check_production_controls.py、translation_control.py复跑需改输出到新目录。回归regression.py --out NEW_DIRECTORY实际接新pass。原数据和失败不能覆盖。

30role通过只针对printed45完整小节；其他第5页m2/m11仍未通过。当前需既有homr模型／Python环境，非独立安装包。
''',encoding='utf-8')
print(json.dumps({'round':18,'written_roles':30,'native_written_control_timed_roles':29,'unmodified_playback_matches':28,'general_goal_complete':False}))
