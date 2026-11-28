"""Publish frozen unseen-score failure rather than hiding it behind past passes."""
import json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round20';load=lambda p:json.loads((ROOT/p).read_text(encoding='utf-8'));v=load('round20/final-verification.json')
for name in ['report.html','evaluation-summary.json']:
    prior=ROOT/name.replace('.html','-round19.html').replace('.json','-round19.json')
    if not prior.exists():shutil.copy2(ROOT/name,prior)
summary={'round':20,'date':'2026-11-12','general_goal_complete':False,'verification':v,'frozen_first_page_evaluation':load('round20/first-page-evaluation.json'),
 'first_native_import':load('round20/native-first/results.json'),'development_native_import':load('round20/native-development/results.json'),
 'source_controls':load('round20/pitch-controls/results.json'),'previous_report':'report-round19.html',
 'conclusion':'Frozen new work fails full-page accuracy. Past development passages do not establish generic OMR. An isolated unintegrated source-ledger pitch prototype improves2 notes without changing rhythm.'}
(ROOT/'evaluation-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
page='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>通用乐谱识别实测 · 第二十轮</title>
<style>body{max-width:1120px;margin:40px auto;padding:0 24px;font:17px/1.75 system-ui;color:#243344;background:#f5f7fa}section{background:white;padding:25px;margin:24px 0;border-radius:14px}h1,h2{line-height:1.35}img{max-width:100%;height:auto}table{border-collapse:collapse;width:100%}td,th{padding:12px;text-align:left;border-bottom:1px solid #ddd}a{color:#075aaf}.bad{color:#99401e}</style>
<h1>新谱冻结实测未通过：通用零错误尚未成立</h1><p>第二十轮 · 2026-11-12 · 《夜曲》Op.15 No.2 · Noctave版末页</p>
<section><h2>先冻结，再识别，最后取得参考</h2><p>下载前已确定最后PDF页，冻结114项识别源码、homr509模型及字体。实际四页PDF选第4页运行完整单页入口；结束并核对114项未变化后，才下载出版社配套MusicXML。首次候选保留，不用后续开发修改覆盖原成绩。参考页对应谱上52–62小节，共244个音符。</p><p><a href="round20/new-work/selection.json">事先选页</a> · <a href="round20/new-work/frozen-before-new-work.json">冻结114项</a> · <a href="round20/new-work/first-inference-frozen-result.json">首次完成记录</a> · <a href="round20/new-work/reference-intake.json">之后取得参考</a></p></section>
<section><h2>真实结果</h2><table><tr><th>指标</th><th>结果</th><th>解释</th></tr>
<tr><td>源页记谱音符／当前输出</td><td>244／239</td><td>有漏音，数目接近不能算通过</td></tr>
<tr><td>音高、谱表、起点、时值、类型及连音字段联合匹配</td><td>69／244</td><td>严格字段比较；一些等效时值的不同连音写法也会算不一致</td></tr>
<tr><td>独立导入原播放时间</td><td>119／237</td><td>只比较有量音符；装饰音序列另列，不能与244混用分母</td></tr>
<tr><td>独立导入去装饰音的记谱时间控制</td><td>120／237</td><td>评估副本，原候选未删装饰音；只2/11小节的有量事件完全一致</td></tr>
<tr><td>后续独立实验</td><td>122／237</td><td>修正2个低音，节奏不改；已是开发样本，不能称新的盲测成绩</td></tr></table>
<p class="bad">新谱整页未通过。这明确否定了“开发片段51/51、242/242或256/256已证明任意谱可靠”的推论。</p><p><a href="round20/first-inference/page-04/source.candidate.musicxml">保留的首次失败候选</a> · <a href="round20/first-page-evaluation.json">逐小节字段结果</a> · <a href="round20/native-first/results.json">独立导入</a> · <a href="round20/final-verification.json">本轮核验</a></p></section>
<section><h2>暴露的问题与一次有限修正</h2><p>第57小节多声部和不等分音群被旧overflow规则当成自由华彩；还有漏音、错误装饰音角色、起音串行化、低加线音高及八度范围问题。拍号在本页为2/4，不能简单改拍号解决节奏。</p><p>实验<code>round20/source_beam_pitch.py</code>用完整实际音梁的音符顺序确认来源身份，再用实际加线重新量音高；不依赖模型猜的音高来排除真实音头。只有实际头／符干／梁、加线和清晰无变音记号同时成立，才允许改音。第61小节两处C#4改回源图A#3；第三处仍不满足当前证据条件，保留错误待修。</p><p>6项实际图像控制通过：擦音头、加线、符干或梁就撤回对应改音。两处修改不改变任何节奏／声部字段。该原型还没有完成旧谱全面回归，未接入生产入口。</p><p><a href="round20/development-pitch-v1/candidate.musicxml">实验候选</a> · <a href="round20/native-development/results.json">实验独立导入</a> · <a href="round20/pitch-controls/results.json">6项反证</a></p></section>
<section><h2>原图与来源</h2><img src="round20/new-work/last-page-preview.png" alt="事先选定的新谱末页，谱上52至62小节"><p>PDF及配套MusicXML来自Noctave，版面页脚标注CC BY4.0；署名包含Noctave edition、The Fryderyk Chopin Institute及chopinscores.org。原始PDF/MXL及授权来源记录随证据保留。参考MusicXML只在识别完成后用于评估。</p></section>
<section><h2>下一步与交付</h2><p>下一步优先修复第57小节自由／有量判定与复调时轴，再处理漏音和来源八度范围；原Op.27未定小音群的全局对齐、tie，以及谱号／跨页八度线、全谱表情仍未完成。旧通用入口没有在本轮调参，114项冻结内容仍未变化。</p><p><a href="round20/REPRODUCE.md">复现步骤</a> · <a href="general-omr-round20-frozen-op15-failure-20261112.zip">源码与失败证据包</a> · <a href="report-round19.html">上一轮开发结果及限制</a> · <a href="evaluation-summary.json">机器汇总</a></p></section></html>'''
(ROOT/'report.html').write_text(page,encoding='utf-8')
checkpoint='''## 第二十轮检查点（2026-11-12，优先于历史）

本轮真正冻结新作验证失败，有实质证据，goalactive未完成。当前生产代码仍第19轮；仅round20实验文件有两音修正，未接入默认入口。所有识别／评估终态，打包状态以round20/delivery-integrity.json为准。

- 冻结114项：所有rhythm/scripts/run入口、homr .py、actual509/seg/staffonnx、glyphmodel、fonts。selection先定ChopinOp15No2最后PDF页，再获取Noctave独立版PDF4pages，选4。actual first-inference完成全114SHA不变，随后获取配套MXL→解container指定score.musicxml。原sha452afdbde329db86ecae5288e600281d10e05719a64cd5e0797b270984660231，首次结果永久保留。
- reference labels52–62，XML ordinal53–63（有pickup0），共244notes=237timed+7grace。candidate239notes=231timed+8grace，严格field69/244，nativeactual119/237，nogracewrittencontrol120/237，2/11bar timedcomplete。baseline240notes、field69、nativeactual67/nograce71。不要把native120/237写成source244分母或“整页识别率”。MusicXML differingequivalenttype/tuplet使field低于native，已透明解释。
- 图页preview目视，sourcePDF+伴随publisher参考。PDFlicenseCCBY4，Noctave/NIFC/chopinscores署名在source.json，ref只afterinfer。初source.json因GBK版权符号写失败修复，不重下载/改PDF；evalwrapper因UTF8修了reader。失败日志保留。
- 新谱printed57/localm6被overflow误free：源RH有3/5/6等值写法（源未必每个数字可见），LH多声部持续。不能用作者未印比例硬写答案；需真实分组/复调时轴推导。printed58/59有ledger/8va问题，printed61还有3个C#4误A#3。
- 隔离round20/source_beam_pitch.py原型：complete actualbeam一一attention几何身份，不用modelpitch门槛；实际ledger/head/stem/rail+CnnclearNone后改pitch；保留samebar nonkey状态疑点。旧beam_evidence±1u漏第三rail时actualslopedparallel独立证明补证。当前2个C#4→A#3正确，第三还不满足证据未改。6pixelcontrols全通过。prototypeapply normalize路径已修，timingfields/number全部保留，印61独立native24→26，整页written120→122/237，actual119→121。没有称盲测成功或生产已修。
- 当前所有114仍SHA不变，原19结果及33default回归保留；原型没全面旧谱回归，不能直接接生产。report20首页明确新谱失败，不用旧片段成功掩盖。round20/REPRODUCE.md，包general-omr-round20-frozen-op15-failure-20261112.zip（交付校验存在再称已包）。

下一步：真正解决printed57有量误free和多声部clock、遗漏5roles、wronggrace/8va；原型第三ledgerpitch及旧谱全面反证/回归。原Op27小音globalalignment/tie和新语义问题仍在，完整通用goal不可complete。

---

'''
for name in ['NEXT.md','README.md','ACCEPTANCE.md']:
    p=ROOT/name;text=p.read_text(encoding='utf-8')
    if '## 第二十轮检查点'not in text:p.write_text(checkpoint+text,encoding='utf-8')
(OUT/'REPRODUCE.md').write_text('''# 第二十轮冻结新谱验证

输入：round20/new-work/chopin-nocturne-op15-no2.pdf，CC BY4.0，完整署名来源见source.json。第4页在下载前按“最后一页”选定。

原实际命令：run_free_cadenza.py --pdf round20/new-work/chopin-nocturne-op15-no2.pdf --pages 4 --out NEW_EMPTY_DIR --glyph-model accidental-cnn/experiment3/model.pt --measured-tuplets --source-accidentals --source-clock --short-octaves --local-source-rhythm --long-source-beams --source-ornaments。Python ../.venv-comparison/Scripts/python.exe，工作目录F:/workspace/omr-research/general-omr。

114项冻结模型/字体/源码与完成时间、后下载reference时间都在new-work。伴随MXL仅评估使用。evaluate_first.py整11小节比较，verify_native_page.py独立原播放与去grace的书写时间控制；二者分母不同，不能混用。结果整页失败，不是用户要求的零漏音/节奏全对。

source_beam_pitch.py是未集成原型，改2pitch保持时间；pixelcontrols6项通过，尚缺旧谱全面回归。首次候选不覆盖；实验不再是盲测。复跑证据脚本请改输出为新目录。
''',encoding='utf-8')
print(json.dumps({'round':20,'frozen_new_work_pass':False,'native_written_first':120,'native_written_development':122,'expected_timed':237,'general_goal_complete':False}))
