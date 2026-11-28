"""Publish honest experimental ornament inventory and retained uncertainties."""
import json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round19';load=lambda p:json.loads((ROOT/p).read_text())
v=load('round19/final-verification.json')
for name in ['report.html','evaluation-summary.json']:
    previous=ROOT/name.replace('.html','-round18.html').replace('.json','-round18.json')
    if not previous.exists():shutil.copy2(ROOT/name,previous)
summary={'round':19,'date':'2026-11-12','general_goal_complete':False,'verification':v,'source_evaluation':load('round19/op27-full-entry/evaluation34.json'),
 'independent_native':load('round19/native-final/results.json'),'prior_round18':load('evaluation-summary-round18.json'),
 'conclusion':'Known developmental ornament passage34/34 pitches and source order recovered. Editorial grace encoding has no fixed tuplet ratio; precise global timing, ties and prefix geometry are not certified.'}
(ROOT/'evaluation-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
changes='；'.join('第'+str(r['page'])+'页：'+(','.join(map(str,r['music_changed_measures']))or'无音乐变化')for r in v['pages'])
page='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>通用乐谱识别实测 · 第十九轮</title>
<style>body{max-width:1140px;margin:40px auto;padding:0 24px;font:17px/1.75 system-ui;color:#243344;background:#f5f7fa}section{background:white;padding:25px;margin:24px 0;border-radius:14px}h1,h2{line-height:1.35}img{max-width:100%;height:auto}a{color:#075aaf}pre{white-space:pre-wrap;background:#eef1f6;padding:15px}.limit{color:#89421e}</style>
<h1>小字号音群：恢复34个音高，保持未定比例</h1><p>第十九轮 · 2026-11-12 · 通用目标仍未完成。</p>
<section><h2>结果与边界</h2><p>Op.27第5页谱上第60小节：两组各9个小字号音符、12个伴奏音、开头三音和弦及中间高音持音，共<strong>34/34音高</strong>核对通过。实际Verovio导入也保留34个音高及两组正确音序。12个伴奏音的记谱起点／时值通过。</p><p class="limit">这不是34/34节奏全对。源图没有印9连音比例，作者排版源码的隐藏倍率不作为识别答案。新输出以明确标注的编辑性装饰音表示小音群，不写固定比例或演奏秒数；全局对齐、连结线／表情及开头和弦的独立图像认证仍不完整。独立导入仍有1个未闭合tie告警。</p><p><a href="round19/op27-full-entry/source-document-meter/page-05.musicxml">实验性可编辑候选</a> · <a href="round19/op27-full-entry/evaluation34.json">源音核对</a> · <a href="round19/native-final/results.json">独立导入与限制</a></p></section>
<section><h2>修复实际漏音来源</h2><p>部分模型分割把谱线和音头粘成宽长块，输出中心落在白纸上。<code>mask_head_cores.py</code>从原始掩码中找紧凑墨迹核心，再用实际扫描图确认；没有按目标音数补音。开发页删除3个无墨迹的异常中心，恢复6个实际核心；其中5个补齐目标左手两组各6音，另1个在前小节，未导致其音乐事件变化。</p><p>中间高音原有音头被重建范围遗漏。新读图核对它的实际头部、符干、附点、加线及8va。小音符的短符干另按真实双梁重新校验。一个指法2曾被旧数字检测当成连音数；现在要求多个不同指法各自对应实际音头，才能撤回这种误判，孤立数字仍留待复核。</p><img src="round19/native-final/excerpt.png" alt="实验性未定时长小音群：34音高保留，编辑性装饰音标注可见"></section>
<section><h2>真实入口、反证与回归</h2><p>完整六页PDF已实际运行；当前六页与第18轮音乐事件比较：CHANGES。</p><p>新功能开启后的实际入口：Op.53第4、7页及Op.45均与此前最终输出逐字节相同。没有把这三次验证说成新功能已跑完原33页；旧33页证据属于默认关闭新开关的旧流程，原识别模块未改。</p><p>9项掩码核心控制、12项音群／持音控制及完整平移控制通过。保留旧掩码，擦掉真实音头便不能恢复；擦持音附点／头／符干或任一手梁／头／符干，整段候选撤回；移除其他指法后，剩下的数字不能被强行解释成指法行。所有生产模块及输入身份已冻结核对。</p><p><a href="round19/final-verification.json">本轮结果</a> · <a href="round19/mask-core-controls-production/results.json">掩码反证</a> · <a href="round19/ornament-controls-production/results.json">音群反证</a> · <a href="round19/translation-control/results.json">完整平移</a></p></section>
<section><h2>如何复跑</h2><pre>F:/workspace/omr-research/.venv-comparison/Scripts/python.exe run_free_cadenza.py
  --pdf INPUT.pdf --out EMPTY_DIRECTORY
  --glyph-model accidental-cnn/experiment3/model.pt --measured-tuplets
  --source-accidentals --source-clock --short-octaves --local-source-rhythm
  --long-source-beams --source-meter --source-ornaments</pre><p>新增<code>--source-ornaments</code>是实验性选择；不开启时保持之前流程。source-meter要求完整PDF。所有结果保留复核状态，原文件与编辑前候选单独保留。工作目录F:/workspace/omr-research/general-omr，按shell规则续行。</p><p class="limit">尚需解决另一个18音尾段、未定小音群与持音的对齐、源连结线、谱号全面核准、跨页八度线和新的未见谱验证。原51/242/256及后续60、30均有明确范围，不能扩成整谱或任意谱零错误。</p><p><a href="round19/REPRODUCE.md">复现说明</a> · <a href="general-omr-round19-ornament34-inventory-tested-20261112.zip">源码与证据包</a> · <a href="report-round18.html">上一轮报告</a></p></section></html>'''.replace('CHANGES',changes)
(ROOT/'report.html').write_text(page,encoding='utf-8')
checkpoint='''## 第十九轮检查点（2026-11-12，优先于历史）

本轮实质进展是源音inventory恢复，不是节奏全通过，goalactive。生产新增6模块和入口--source-ornaments实验选择；旧默认识别模块未改。完整6页任务及控制终态，无推理需要重启（若delivery-integrity不存在，打包仍需核对）。

- 新mask_head_cores从实际noteheadmask distance核心＋scan ink恢复，拒绝中心白纸且尺寸异常对象。开发p5删3加6；LH原只11个输出（含错chord/重复）→真12个，加入普通无beam持音后全source34=18small+12bass+3prefix+1held。mask所有IDs重建，必须实际重detectbeam，不可继续用旧IDs缓存。
- held_source_note实际stem/head/dot/ledger/8va恢复中高Eb7，quarterdot作为written skeleton。cue_beam_evidence解决小字体短stem，不是降低普通stem全局门槛。fingering_rows用实际多数字多head对应识别指法行，不能把单独数字当指法；true3仍需measured路径。
- unmeasured_ornaments只完整普通伴奏覆盖meter、多个实际小字号组、真实heldprincipals/printed值及与bass列对齐，拒绝未解释numeral，输出editorial grace无固定ratio/秒。openingchord原模型结构仍未独立图像完整核准。ornament_export保留prefix tie产生open tie警告，不能说tie全对；18grace是编辑性表达，不宣称原谱literalgrace。
- 真实runner-page05 candidateSHAe53cda9d4317c6ecb261c7f9e59b177acc348ddf07ca4d382f2ffc35257b136c，完整入口round19/op27-full-entry source-document-meter/page-05.musicxml恢复6/8。reference/op27-bar60-34-source-inventory.json只评估：34/34音高、18small源顺序、12basspitch/timing通过；native-final实际MIDI/MEI34音及18顺序通过。小音精确时值/全局对齐明确false。
- 新功能ON真实Op53p4/7和Op45全部byteidentical，原51/242/256中相应输出保留；未说featureON33page全测。完整六页变化详见round19/final-verification.json。默认旧33源模块身份保留不等新开关全覆盖。
- production frozen：9maskcontrols+12ornamentcontrols+fulltranslation通过；擦head/dot/stem/rails/neighborfingerrows拒绝。先前编辑性scope重复8已修，旧candidate-before-scope-fix保留。所有小原型保留，生产import不读round19或reference。
- 报告及summary更新19，旧18保留。包general-omr-round19-ornament34-inventory-tested-20261112.zip，round19/delivery-integrity.json需实际核对后才称打包完成。用户最新日期11/12。

剩余：p5m2/print51的18音尾段，小音群/持音关系和真实tie保留，sourceprefixchord全面读图，谱号全面、crosspage8va15ma、复杂polyphony、全符号与新未见谱。34只是音高inventory不替代“节奏无误”目标。

---

'''
for name in ['NEXT.md','README.md','ACCEPTANCE.md']:
    p=ROOT/name;text=p.read_text(encoding='utf-8')
    if '## 第十九轮检查点'not in text:p.write_text(checkpoint+text,encoding='utf-8')
(OUT/'REPRODUCE.md').write_text('''# 第十九轮复现

工作目录F:/workspace/omr-research/general-omr，Python ../.venv-comparison/Scripts/python.exe。

运行run_free_cadenza.py --pdf INPUT.pdf --out NEW_DIRECTORY --glyph-model accidental-cnn/experiment3/model.pt --measured-tuplets --source-accidentals --source-clock --short-octaves --local-source-rhythm --long-source-beams --source-meter --source-ornaments。

实验开关source-ornaments先恢复掩码实际核心，重新检测梁，随后识别未标比例小音群。最终文件以manifest候选路径为准；编辑前候选保留。它只保证本轮明确的34音高inventory与局部普通伴奏，不认证小音群精确时长、全局对齐、tie/slur或任意谱。

evaluate34.py --candidate OUTPUT_PAGE5 --out NEW_JSON，verify_native34.py --candidate OUTPUT_PAGE5 --out NEW_DIR。原始作者源码仅评估侧，不用于推理比例。实验grace表示是编辑性选择，并非原源grace标签。

production_controls.py及ornament_translation.py复跑请改输出到新目录，保留历史。需已有Python/homr环境；Windows字体不随包分发，不是独立安装程序。
''',encoding='utf-8')
print(json.dumps({'round':19,'source_pitches':34,'exact_small_note_timing_certified':False,'general_goal_complete':False}))
