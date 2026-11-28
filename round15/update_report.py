"""Publish the corrected evaluation and reproducible development checkpoint."""
import hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round15'
load=lambda p:json.loads((ROOT/p).read_text())
for name in ['report.html','evaluation-summary.json']:
    previous=ROOT/name.replace('.html','-round14.html').replace('.json','-round14.json')
    if not previous.exists():shutil.copy2(ROOT/name,previous)
op45=load('round15/runner-op45-final/evaluation.json');native=load('round15/runner-op45-final/native/native-verification.json')
reg=load('round15/prior-regression-verification.json');op53=load('round15/op53-evaluation.json');oldnative=load('round15/op53-native/results.json')
controls=load('round15/source-controls/results.json');priorcontrols=load('round15/prior-source-controls/results.json')
assert op45['complete_cadenza_pitch_rhythm_and_free_notation_pass'] and native['complete_cadenza_pass']
assert reg['all_musical_events_preserved'] and reg['all_xsd_valid'] and all(r['byte_identical'] for r in reg['rows'])
assert op53['old_selected_checks_passed']==51 and oldnative['all_four_native_pass'] and oldnative['exact_native_matches']==242
assert controls['all_pass'] and priorcontrols['all_pass']
for file in ['prior-regression/frozen.json','source-controls/frozen.json','prior-source-controls/frozen.json']:
    assert all(hashlib.sha256(Path(r['path']).read_bytes()).hexdigest()==r['sha256'] for r in load('round15/'+file))
summary={'round':15,'date':'2026-11-11','general_goal_complete':False,
 'op45_development':op45,'op45_native':native,'op53':op53,'op53_native':oldnative,'regression':reg,
 'source_controls':controls,'prior_source_controls':priorcontrols,
 'evaluation_correction':{'old_reported_local_and_native':216,'corrected_unchanged_candidate_local':225,'corrected_unchanged_candidate_native':224,
 'reason':'Evaluation incorrectly applied an extra sounding octave to LilyPond relative pitches inside ottava. Fixed evaluation only; historical files retained.',
 'baseline_candidate_sha256':'7995042b3e41fe312b4c46b14930c59926531c6eb39e11c6666e70e51ea4a913'},
 'sample_status':'Op45 was frozen at first inference, now used for development; current256 is not a new unseen-score result',
 'known_limits':['Actual clef/meter evidence incomplete; Op27 source6/8 remains3/4','Cross-page8va/15ma and arbitrary polyphony not covered','Full scores, slurs, ties, dynamics and original engraving not certified'],
 'performance_seconds':None,'fixed_free_cadenza_tuplet_ratio':False}
(ROOT/'evaluation-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
page='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>通用乐谱识别实测 · 第十五轮</title>
<style>body{max-width:1150px;margin:45px auto;padding:0 25px;font:17px/1.7 system-ui;color:#243344;background:#f5f7fa}section{background:white;padding:25px;margin:25px 0;border-radius:14px}h1,h2{line-height:1.3}img{width:100%;height:auto}table{border-collapse:collapse;width:100%}td,th{padding:12px;text-align:left;border-bottom:1px solid #ddd}a{color:#075aaf}pre{overflow:auto;background:#eef1f6;padding:15px}.limit{color:#8b441c}</style>
<h1>华彩识别：Op.45 完整 256 音通过，旧谱结果保持</h1><p>第十五轮 · 2026-11-11 · 本地 homr 源图重建流程 · 通用目标仍未完成</p>
<section><h2>实际运行结果</h2><table><tr><th>范围</th><th>结果</th><th>含义</th></tr>
<tr><td>原 Op.53</td><td>51/51；四段华彩 242/242</td><td>重新逐项检查及实际 Verovio 导入通过；非全14页所有符号认证</td></tr>
<tr><td>Op.45 最后一页三行华彩</td><td>256/256</td><td>完整音高、两手顺序、书写时值及自由记谱通过；实际独立导入也为256/256</td></tr>
<tr><td>旧谱回归</td><td>33/33 页逐字节相同</td><td>与上一轮最终文件比较；保留旧440音片段和四页普通谱既有验证</td></tr>
<tr><td>实际图像反证</td><td>新增11/11，旧14/14</td><td>擦字形、擦八度线、争用同一字形、平移及旧长符干等控制</td></tr></table>
<p>Op.45 此轮已用于开发，不能把修复后的256/256称为另一份未见谱的泛化成绩。完整入口使用同图模型缓存重新检测／重建，结果与开发验证文件逐字节相同。</p>
<p><a href="round15/runner-op45-final/page-04/source.candidate.musicxml">Op.45 当前输出 MusicXML</a> · <a href="round15/runner-op45-final/evaluation.json">逐音评估</a> · <a href="round15/runner-op45-final/native/native-verification.json">独立导入</a> · <a href="round15/prior-regression-verification.json">33页回归</a></p></section>
<section><h2>更正上一轮评估</h2><p>旧报告写216/256。评估代码把 LilyPond 中已经表示实际音高的相对音符，再额外加了一次八度。使用更正参考重评<strong>同一个未改候选</strong>，本地字段为225/256，实际独立导入为224/256。这部分增长来自评估修正，不是识别提升；识别修改后的成绩才是256/256。</p><p>原参考、失败结果、首次候选和旧报告全部保留。剩余旧错误主要来自双音和弦中被忽略的升号／还原号，以及跨系统最后四次双音攻击的自由华彩续接。</p>
<p><a href="round15/corrected-frozen-test-evaluation.json">更正后的原候选评估</a> · <a href="round15/corrected-frozen-native/native-verification.json">更正后的原独立导入</a> · <a href="reference/op45-cadenza256-source-checked-v2.json">更正参考</a> · <a href="report-round14.html">保留的旧报告（含上述错误）</a></p></section>
<section><h2>可复用规则及反证</h2><p><code>source_glyph_ownership.py</code>从实际源图分离变音记号，用通用字体形状、音头基线和距离共同确定所属音符；同一实体字形只能归属一个音头。明确字形可覆盖含相邻和弦干扰的宽窗口CNN判断，保留两者的证据。自由华彩短尾段要求前段已确认，且存在实际同声部／相邻谱表的八度线续接和当前有效范围。</p><p>擦去实际升号后对应变音从+1变0；擦去还原号后从0变-1。保留旧模型与分割缓存，删除续接的数字、虚线或终止钩任一部分，都撤回短尾段自动续接；平移后155个字形归属一致。测试按真实图像几何选取目标，不读取参考答案。</p>
<p><a href="round15/source-controls/results.json">新增11项控制</a> · <a href="round15/prior-source-controls/results.json">旧14项控制</a> · <a href="round15/op53-evaluation.json">原51项</a> · <a href="round15/op53-native/results.json">原242音独立导入</a></p>
<img src="round15/previews/op45-cadenza-1.png" alt="Op45完整自由华彩当前输出，256音，无固定拍号"><p>预览为可编辑输出的独立排版，已目视检查。八分时值表达自由华彩的书写顺序，不宣称固定演奏秒数。末尾左手保留的单独符尾与源梁排版不完全一致。</p></section>
<section><h2>复跑与剩余问题</h2><pre>F:/workspace/omr-research/.venv-comparison/Scripts/python.exe run_free_cadenza.py
  --pdf INPUT.pdf --out EMPTY_DIRECTORY
  --glyph-model accidental-cnn/experiment3/model.pt --measured-tuplets
  --source-accidentals --source-clock --short-octaves --local-source-rhythm
  --long-source-beams</pre><p>按所用shell正确续行。工作目录为F:/workspace/omr-research/general-omr。原模型仓库和历史输出保留。</p>
<p class="limit">尚需解决实际谱号／拍号证据（Op.27原6/8仍为3/4）、跨页8va/15ma、任意复调和全谱连线／力度等；还需新的未见谱验证。当前不能承诺任何乐谱都51/51或零漏音。</p>
<p><a href="round15/REPRODUCE.md">本轮复现</a> · <a href="general-omr-round15-op45-256-regression33-tested-20261111.zip">源码及证据包</a> · <a href="evaluation-summary.json">机器汇总</a></p></section></html>'''
(ROOT/'report.html').write_text(page,encoding='utf-8')
checkpoint='''## 第十五轮检查点（2026-11-11，优先于以下历史）

本轮有实质进展，通用goal仍active。实际项目F:/workspace/omr-research/general-omr。Op45已转开发样本，不再称未见谱；其余整页和前三页未认证。

- 评估更正：旧216错误地把LilyPond ottava再加八度。原candidate未改，正确本地225/256、独立native224/256；不是识别提升。原参考／失败结果保存在round15/evaluation-corrections，旧报告report-round14.html保留；v2参考reference/op45-cadenza256-source-checked-v2.json。
- 新rhythm/source_glyph_ownership.py：实际独立字形、通用字体distance<.6/margin>.6、pitchbaseline residual<.4、gap.2–2.5unit；cancelnatural+newsign规则，同glyph只能owned一次。source_cadenza.py保留旧CNN及强字形证据覆盖；同声部相邻staff实8va续接支持>=2个attack短尾段，并要求当前confirmed span范围。无谱名／expected音数／reference读取。
- 实际入口round15/runner-op45-final/page-04/source.candidate.musicxml SHA9b174b00120e050133f0011faeaa300a87d7edc4fc1c22d0245364e32a009596，与development-v1字节相同。完整三行localm7/8/9共256/256；实际Verovio native也是256/256。均free，performance_seconds null。预览摘录移除前普通段继承time，避免图中假4/4；实际candidate不改。
- round15/prior-regression33页全部与round14/final-verified逐字节相同、XSD通过，保留旧440与Moonlight200/Schubert220/Pathetique267/Mozart230证据。Op53重新检查51/51、四华彩242/242且native242/242。独立导入仍有旧slurwarnings，非全符号认证。
- round15/source-controls11/11实际源图反证：erase升/还原号撤回shape并改变alter1→0/0→-1；同glyph仅1owner；平移37/23后155owned保持；erase末段8va的hook/dashes/digit分别撤回shortfreetail；源码frozen。旧14反证在prior-source-controls全部重跑通过。所有modeltokens/heads/beam缓存保留，不靠删缓存促成反证。
- 报告/evaluation-summary已15轮。round15/REPRODUCE.md，源码证据包general-omr-round15-op45-256-regression33-tested-20261111.zip，打包校验记录round15/delivery-integrity.json（检查其存在再宣称打包完成）。历史ZIP保留。

下一步仍需真实clef/meter像素独立验证与修复（旧round7/evidence_controls.py擦clefFAIL，Op27 6/8vs3/4）、跨页8va15ma、全谱/任意复调和新未见华彩。不能从已知开发谱通过标complete。所有本轮模型、入口、回归、图像控制终态，无推理待重启。

---

'''
for name in ['NEXT.md','README.md','ACCEPTANCE.md']:
    p=ROOT/name;text=p.read_text(encoding='utf-8')
    if '## 第十五轮检查点' not in text:p.write_text(checkpoint+text,encoding='utf-8')
(OUT/'REPRODUCE.md').write_text('''# 第十五轮复现

工作目录：F:/workspace/omr-research/general-omr。Python：../.venv-comparison/Scripts/python.exe。

当前实际入口：
```powershell
& ../.venv-comparison/Scripts/python.exe run_free_cadenza.py --case round14/op45-independent-test/baseline/page-04 --masks round14/op45-independent-test/page-04/masks --out NEW_EMPTY_DIRECTORY --measured-tuplets --source-accidentals --source-clock --short-octaves --local-source-rhythm --long-source-beams --glyph-model accidental-cnn/experiment3/model.pt
```

评估：round15/evaluate_development.py --candidate OUTPUT_XML --out NEW_JSON；独立导入：round15/verify_native.py --candidate OUTPUT_XML --out NEW_DIRECTORY。评估独立读取v2参考，识别不读取。

回归构建：round14/rebuild_final_candidates.py --out NEW_DIRECTORY（原脚本内部比较round13；本轮verify_regression.py另按round14最终文件比较）。round15/source_controls.py及prior_source_controls.py包含本轮25项实际图像反证。复跑这些证据脚本请先改输出到新目录，保留现有历史。

原candidate旧216评估错误已透明更正为225本地／224独立导入；本轮修复256属于开发成绩。自由华彩无固定演奏时间。不能声称整谱／任意谱全对。
''',encoding='utf-8')
print(json.dumps({'round':15,'op45_native':256,'prior_pages_byte_identical':33,'new_controls':len(controls['results']),'old_controls':len(priorcontrols['results'])}))
