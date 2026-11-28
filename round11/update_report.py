"""Record current whole-page successes, genuine failures and next owners."""
import hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];folder=ROOT/'round11'
read=lambda p:json.loads((ROOT/p).read_text())
sch=read('round11/schubert220-verification.json');moon=read('round11/new-work/frozen-test-evaluation.json');op=read('round11/op53-new-entrypoint-evaluation.json')
controls=read('round11/evidence-controls/results.json')+read('round11/new-glyph-controls/results.json')+read('round11/op53-glyph-controls/results.json')
reg=read('round11/final-exporter-regression/results.json');ordinary=read('round11/ordinary/results.json')
assert len(controls)==11 and all(x['passed']for x in controls)
assert len(op['pages'])==14 and all(p['xsd_valid']for p in op['pages'])
assert all(r['byte_identical_to_original_valid_output']for r in reg)
frozen=read('round11/new-work/frozen-before-new-work.json')
drift=[x for x in frozen if hashlib.sha256(Path(x['path']).read_bytes()).hexdigest()!=x['sha256']]
assert len(drift)==1 and Path(drift[0]['path']).name=='source_cadenza.py'
for current,historical in [('report.html','report-round10.html'),('evaluation-summary.json','evaluation-summary-round10.json')]:
    if not(ROOT/historical).exists():shutil.copy2(ROOT/current,ROOT/historical)
summary={'date':'2026-11-11','round':11,'general_goal_complete':False,
 'conclusion':'Ordinary-note accidental repair now uses independent scan-classifier and generic-font shape evidence. Schubert first-page development sample passes. Frozen new Moonlight page and full original Op53 general-entrypoint regression fail.',
 'schubert_development_full_page':sch,'new_source_alteration_edits':{'schubert_sharps':2,'other_nocturne_double_flats':4,'schumann_naturals':2,'op53_natural_double_sharp_sharp':3,'total':11,
 'scope':'Schubert full220-note page source-certified; remaining9 glyph alterations at matched baseline heads verified for accidental meaning only, not every step/register or entire surrounding measure.'},
 'independent_new_work':moon,'original_op53_new_full_entrypoint':op,
 'selected_prior_development_pitches_retained':440,'old_complete_op53_specialized_outputs_preserved':True,
 'pixel_controls':controls,'ordinary_eight_pages':ordinary,
 'code_identity':{'pre_new_work_frozen_files':84,'all_unchanged_at_first_new_work_evaluation':True,
   'post_test_exporter_fix':'Only source_cadenza.py changed later: omit zero-duration backup for empty staff. Model and recognition code unchanged.',
   'pre_fix_exporter_snapshot':'round11/new-work/code/rhythm/source_cadenza.py','final_reexport_byte_identical_valid_outputs':len(reg),
   'frozen_new_moonlight_candidate_byte_identical_under_final_exporter':True},
 'export_failure_and_recovery':{'original_pdf_entrypoint_exit':1,'failed_page':7,'cause':'empty upper-staff voice produced backup duration0',
   'fixed_by':'emit backup only when cursor>0','completed_baseline_model_pages':14,'fresh_model_inference_repeated':False,
   'resumed_real_cached_case_entrypoints_pages':list(range(7,15)),'all14_final_candidates_xsd_valid':True},
 'unfinished':['Moonlight page1 bar12: lower-position sustained bass reserves the slot until beat4, shifting new lower triplet plus upper quarter one beat late; needs distinct logical voices across staff handoff.',
 'Op53 new general14-page result49/51, old specialized51/51 is not a general pass. p5 opening short3-dash8va not handled; p14 opening duplicated/misplaced first run head.',
 'Op53 four source-read cadenzas: only p2 complete50/50 passes; p4 has61 instead of64, p7 has66 instead of64, p14 count64 but stream grouping/timing wrong.',
 'Historical actual-clef erasure control still fails; meter6/8 vs3/4, arbitrary polyphony, cross-page octave and complete independent whole-score validation remain open.'],
 'reference_used_for_inference':False,'performance_seconds_for_free_cadenza':None}
(ROOT/'evaluation-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
(folder/'evaluation-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
body='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>通用OMR第十一轮：普通变音修复与完整回归失败</title>
<style>body{font:17px/1.65 system-ui,sans-serif;background:#f4f6f8;color:#162538;max-width:1120px;margin:40px auto;padding:0 28px}h1{font-size:34px;line-height:1.3}h2{margin-top:30px}section{background:white;border:1px solid #dbe2ea;border-radius:12px;padding:24px;margin:22px 0}table{border-collapse:collapse;width:100%}td,th{border-bottom:1px solid #dbe2ea;padding:12px;text-align:left}img{max-width:100%;background:white}a{color:#145aa6}.bad{color:#b12727;font-weight:bold}.ok{color:#196c44;font-weight:bold}.small{color:#4f5e70;font-size:14px}</style>
<h1>普通临时变音已改进；通用识别仍未达标</h1><p>第十一轮 · 2026-11-11 · 当前原图、代码和实际输出为准</p>
<section><strong>本轮修复舒伯特两处 E♯，但新谱与原谱完整回归继续暴露问题。</strong><p>舒伯特Op.90 No.2第1页修复后220/220音高与234/234音符／休止节奏吻合；这是开发样本。冻结后新测《月光奏鸣曲》第1页，200个音高都在，但第12小节4个音晚1拍，只有201/205节奏事件吻合。</p><p class="bad">原Op.53新通用入口全14页：49/51，四段华彩仅1段完整通过。历史专用方案51/51、242/242原产物保留，不能拿它替代新通用入口的失败。</p></section>
<section><h2>实测范围与结果</h2><table><tr><th>测试对象</th><th>当前结果</th><th>如何解读</th></tr>
<tr><td>舒伯特Op.90 No.2第1页</td><td class="ok">220/220音高；234/234节奏事件</td><td>本轮修复两处升号后通过；已用于开发，非独立新作</td></tr>
<tr><td>贝多芬《月光奏鸣曲》第一乐章第1页</td><td class="bad">音高200/200；联合音高与时间196/200；节奏201/205</td><td>代码冻结后新作品测试；整页失败，保留原输出</td></tr>
<tr><td>原肖邦Op.53全14页，新通用入口</td><td class="bad">49/51；四段华彩1/4完整通过</td><td>14页都实际输出并校验；没有用历史正确页填补</td></tr>
<tr><td>此前李斯特／肖邦／德彪西选定开发片段</td><td>440个所选音符保持</td><td>相关完整重建小节事件不退化；不是全谱准确率</td></tr></table></section>
<section><h2>本轮新增代码：普通小节临时变音</h2><p>原图“还原号＋升号”的组合被homr仅保留还原含义。新增source_accidentals路径：以原生成器重放核实音符身份，一对一定位真实音头，独立分离谱线与变音符号，用通用Bravura/Leland形状模板和现有扫描分类器共同确认，再修改该音的alter。右侧变音号和左侧取消前缀分别留证据。同小节相同书写音高的作用域独立处理，重建华彩小节保留既有专门图路径。</p><p>实际核对11处新变音修改：舒伯特2处升号、两首肖邦夜曲4处重降、舒曼2处还原、Op.53另3处还原／重升／升号。除舒伯特整页外，其余9处仅认证实际变音意义，未因此宣称全部音级／八度或整小节正确。</p><p>本轮11/11像素控制通过：擦目标升号不再修改；只擦取消还原号或前音升号仍恢复相同目标升号；整体平移保持；另7项擦真实符号后相应修改消失。没有读取曲名、页号、旋律答案或期望计数。八个普通页有2处真实还原号修正，不能把“有改动”当误触发。</p><p><a href="rhythm/source_accidentals.py">普通变音代码</a> · <a href="rhythm/accidental_shapes.py">独立形状证据</a> · <a href="round11/schubert220-verification.json">220音核准</a> · <a href="round11/runner-schubert/page-01/source.candidate.musicxml">舒伯特完整输出</a> · <a href="round11/previews/schubert220-corrected.musicxml">可编辑预览</a></p></section>
<section><h2>新作品失败：音高齐全，换手时钟错误</h2><p>《月光奏鸣曲》第12小节，原谱下移的三个伴奏音应在3、10/3、11/3开始，上声部四分音符应在3开始。实际输出为4、13/3、14/3以及4，小节终点从4扩到5。模型把下移伴奏和仍持续的低音复用lower位置，生成器等待低音结束；它没有把物理谱表与逻辑声部分开。</p>
<img src="round11/previews/moonlight12-source.png" alt="原谱第12小节末，三音伴奏下移与上声部四分音同时开始">
<p><a href="round11/new-work/frozen-test-evaluation.json">新谱逐项失败</a> · <a href="reference/moonlight-page01-manual-author-source.json">200音及5休止完整参考</a> · <a href="round11/moonlight-independent-test/page-01/source.candidate.musicxml">保留错误的实际输出</a> · <a href="round11/previews/moonlight12-timing-failure.musicxml">错误小节可编辑摘录</a></p><p class="small">原谱来源为Mutopia276；排版者Stewart Holmes，维护者Chris Sawer，CC BY-SA2.5。作者音符源码仅评估使用。其余22页未测试，力度、踏板、连线与排版未核准。</p></section>
<section><h2>原Op.53完整新入口回归</h2><p>全14页基线实际重跑完成。修复流程第7页曾因空上声部导出backup duration0而中断；保留失败日志，修复为cursor&gt;0才写回退后，从已完成模型缓存继续第7—14页。没有重新推理已完成模型，也没有绕开校验。最终14个文件均XSD有效。</p><p>音乐仍失败：第5页首个短8va下八度没有恢复；第14页首和弦多出一个被错误安排在起点的run音。四段华彩：第2页完整50/50通过；第4页61音而非64；第7页66音而非64；第14页64音但分组／起点不对。音数相同不代表音符和节奏正确。</p><p>评估按原图两条逻辑旋律线，允许任意XML声部编号和跨物理谱表；不会因voice编号从5改为6而误判。即使如此，仍只有1/4段完整通过。</p><p><a href="round11/op53-new-entrypoint-evaluation.json">14页51项与四华彩详细结果</a> · <a href="round11/op53-resumed-pages.json">实际产物路径与恢复来源</a> · <a href="round11/logs/op53-full-entrypoint.log">原失败日志</a></p></section>
<section><h2>代码身份与未完成项</h2><p>新作品下载前冻结84项代码、模型、字体，第一次完整评估时均保持。之后仅source_cadenza修复零回退导出；新谱实际候选及此前15个有效产物在最终导出器下重建，字节完全相同。冻结测试的旧拥有源码保留，未把调参后的结果冒称独立测试。</p><p class="bad">继续未完成：跨谱表复调时钟；Op.53短8va、漏头／误分组和完整242音；真实谱号像素校验；6/8与3/4拍号；跨页8va／15ma；独立整谱验证。</p><p><a href="round11/evidence-controls/results.json">组合升号4项控制</a> · <a href="round11/new-glyph-controls/results.json">夜曲／舒曼4项控制</a> · <a href="round11/op53-glyph-controls/results.json">Op.53三项控制</a> · <a href="round11/final-exporter-regression/results.json">15项字节回归</a> · <a href="evaluation-summary.json">完整结构化结果</a> · <a href="report-round10.html">第十轮历史报告</a></p></section></html>'''
(ROOT/'report.html').write_text(body,encoding='utf-8')
checkpoint='''## 第十一轮：普通变音修复、整页新作与原谱完整回归（2026-11-11）

本轮是实质进展，通用目标仍active，未完成。最新report.html／evaluation-summary.json已更新。原homr与Audiveris干净，cwd仍旧managed Audiveris目录，业务用本项目绝对路径。

### 当前代码与真实结果

- 新rhythm/accidental_shapes.py：实际像素去长谱线、连通字形、通用Bravura/Leland模板双向chamfer＋IoU、类别间margin；基线位置由SMuFL字体实际bounds映射。分类不读取decoder音高。新source_accidentals.py：生成器重放身份、一对一源头、前一实际head边界、CNN与独立字形共同支持、右侧变音与左取消natural前缀分开、glyph唯一归属、同小节staff/step/octave作用。保留没有证据的基线，不用none强删升降。记录xml_note_index，不能假定align fallback顺序等于原XML序号。只改alter，note count/step/octave/type/tuplet/duration/onset保持。华彩重建targets排除，避免重写旧正确片段。
- run_free_cadenza.py新增--source-accidentals，必须--glyph-model；与--measured-tuplets可并用。普通纠正后实际输出source.candidate.musicxml，manifest记source_accidental_pitch_changes和changed_measures并集。重建audit是普通变音前阶段，另保存完整变音audit，不把旧“其它小节不变”用作最终文件声明。
- 舒伯特page1真实入口round11/runner-schubert：两处E#4恢复，220/220音高、234/234全部可见音符／休止节奏字段，sha b278c861703bfca67187b32d475373214287ddb9845294fbe3264eaf7c6bca80。round11/schubert220-verification.json。这已是开发样本，非独立新作。其余12页和力度连线未验。
- 新增共11处source-glyph改变：Schubert2升号、Op27三处／Op9一处重降、Schumann p9 B-natural及p12 E-natural、Op53 p4 A-natural/p9 F-double-sharp/p12 D-sharp。原图crop在round11/probe，逐个目视看过。除舒伯特整页外，另9处只认证实际变音含义，不额外认证全音级／八度或整measure。11/11像素控制通过：round11/evidence-controls4、new-glyph-controls4、op53-glyph-controls3。8普通页普通变音新增2处真实natural，不是误触发。
- 旧440开发音所在完整重建小节音乐事件保持（round11/preserved440-verification.json），最终exporter重导出15个此前有效candidate字节相同，包括旧7页、舒伯特、新作Moonlight和Op53前6页，round11/final-exporter-regression/results.json。15个普通／回归新postpass候选XSD均通过。

### 冻结新作：Moonlight整页音乐FAIL（下一步核心时钟）

在下载前冻结84项拥有code／weights／fonts，round11/new-work/frozen-before-new-work.json。首次评估全部保持；后来仅source_cadenza.py零backup格式修复改变，旧拥有文件保留于round11/new-work/code/rhythm/source_cadenza.py，新最终导出新作产物仍字节一样。不要误称84项现在都未改，也不要把Moonlight再次当未开发新作。

Mutopia276 Beethoven Op27 No2 first movement，PDF23页，事前选1；实际run round11/moonlight-independent-test，音高200/200都在，精确音乐联合196/200，节奏201/205（200音+5rest）。reference/moonlight-page01-manual-author-source.json为整页手读与evaluation-only作者topmain/topsecondary/bottom对照，推理不读。m12下移LH triplet应3,10/3,11/3，actual4,13/3,14/3；RH F#4quarter应3实际4；endpoint应4实际5。新变音pass没改，不能当新模块成功。source与错误保留round11/new-work/frozen-test-evaluation.json，sha ed1b35871c1375a1f3a03765c97a43091ad255e81e181ee087c2039dd459e53a。其余22页未测。

原因已读 owning homr/music_xml_generator.py GroupClock.wait_for_voices：model把lower长低音与后段下移伴奏同用lower position，voice_free lower到beat4，末group被等待1拍。tokens ti279 RHquarter(F4# upper) chord281(F3# lower triplet)→282C4#/283E4 lower。在source 12bar最后伴奏跨手，与持续低音应并行逻辑声部。不要简单把所有溢出小节缩放或改duration，需实际beam/stem与同组源图支持，voice identity可跨physical staff。

### 原Op53新完整入口：真实FAIL，不能用历史51/51顶替

round11/op53-full-entrypoint全14页模型baseline已完成，修复case到p7因空RH导出backup duration0被XSD拒绝exit1。已修source_cadenza.export_candidate两处if staff1 and cursor>0，音事件不变；保留failurelog。round11/resume_op53.py用已完成baseline和匹配masks，actual --case入口继续7-14，未重跑任何模型。所有终态exit0（原失败run exit1保留），全部14候选XSD有效。路径round11/op53-resumed-pages.json，最终round11/op53-new-entrypoint-evaluation.json。

结果49/51，不是51/51。fail1 p5m1RH onset0 expectedEb6/Eb7 actualEb6/Eb5；baseline octave-audit无spans/changes，当前长8va检测至少4dash，不认真实短3dash8va，旧homr-51短span代码曾能认且有Audiveris独立确认。fail2 p14m1LH onset0期望Bb2/F3/Db4，实际多A2。四段：p2m14全50/50、两条22音、同起点、自由8th通过；p4m5只有61而非64；p7m5有66而非64；p14m1虽64但prefix多一runhead／声部碎裂错，不能算正确。评估已修正允许任意voice编号，用源图完整逻辑旋律线比对，不能按physical staff或旧voice5编号误判。原专用51/51＋242/242文件未变，通用新入口没有达到，保持目标完整。

### 下一步与未完成范围

1. 泛化修跨谱表复调clock：Moonlight m12实际下一group lower是新的逻辑伴奏声部，不能等待持续低音；普通staff handoff／rests／持续复调要统一，不依赖页号／expected count。
2. 原Op53新回归49/51、四段仅1/4通过必须解决：短8va实际3dash、源图head到两条逻辑旋律归属、p4漏3、p7多2、p14错起点及碎裂声部。不要用旧保留脚本或只有音数证明完成。可复用旧short_octave图像规则，但要新的泛化证据与反证，别改旧6个scripts。
3. 历史真实谱号erase FAIL、Op27 6/8原拍号、任意多声部／跨页8va15ma、独立全谱source annotation仍待完成；有限完整page通过非通用全谱无错。

当前没有live Python模型／beam／控制进程。所有已完成任务勿重复启动；新工作应复用真实缓存但针对新实现必要复核。报告第十一轮，预览／包核实在round11/delivery-integrity.json（生成后存在），历史round10报告与ZIP保留。

---

'''
for name in ['NEXT.md','README.md','ACCEPTANCE.md']:
    p=ROOT/name;old=p.read_text(encoding='utf-8')
    if '## 第十一轮：'not in old[:1000]:p.write_text(checkpoint+old,encoding='utf-8')
print(json.dumps({'report':'report.html','schubert':'220/220 and234/234 development','new_moonlight':'196/200 joint,201/205 rhythm FAIL','op53':'49/51;1/4 cadenzas PASS','controls':'11/11','general_goal_complete':False}))
