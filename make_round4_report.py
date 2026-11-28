"""Report source-backed cadenza reconstruction and retain unsuccessful tests."""
import hashlib,html,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def load(p):return json.loads((ROOT/p).read_text())
pitch=load('round4/cadenza-verification.json');controls=load('round4/reconstruction-controls-final/results.json')
octave=load('round4/octave-final/results.json');comparison=load('round4/octave-final/regression-comparison.json')
ordinary=load('round4/ordinary-page-controls/results.json')
regression=load('round4/regression-op53-final/verification.json')
accidentals=[load(f'accidental-cnn/experiment{i}/real-evaluation.json')for i in [1,2,3]]
audiveris=load('accidental-cnn/audiveris-probe/glyph-comparison.json')
assert pitch['complete_selected_pitched_events_matched']==193
assert len(controls)==5 and all(r['passed']for r in controls)
assert len(octave)==29 and sum(r['published_modified']for r in octave)==64
assert len(comparison)==29 and all(r['identical']for r in comparison)
assert len(ordinary)==8 and all(r['passed_no_candidate_selection']for r in ordinary)
oct_controls=load('round4/octave-controls-final/results.json')+load('round4/octave-controls-prior-new-final/results.json')
assert len(oct_controls)==30 and all(r['passed']for r in oct_controls)
assert regression['old_checks_passed']==51 and regression['all_cadenza_pitches_matched']==242
summary={'status':'one_complete_two_system_cadenza_reconstructed_and_source_checked_general_problem_incomplete',
         'general_goal_complete':False,'other_works':11,'other_selected_pages':29,
         'cadenza':pitch,'cadenza_reconstruction_evidence_controls':[5,5],
         'ordinary_page_candidate_selection_controls':[8,8],
         'previous_octave_source_checked_changes_preserved':64,'octave_event_regression_pages_identical':[29,29],
         'octave_evidence_controls':[30,30],
         'original_op53_regression':{'pages':14,'selected_checks':[51,51],'four_cadenza_heads':[242,242]},
         'accidental_classifier_development':[{'experiment':i,'real_windows_correct':a['correct'],'real_windows':a['examples'],
                                             'source_real_images_used_for_training':a['source_real_images_used_for_training']}for i,a in zip([1,2,3],accidentals)],
         'audiveris_independent_glyph_comparison':{'correct':audiveris['audiveris_correct'],'total':audiveris['examples'],
                                                 'integrated_into_automatic_repair':False},
         'new_independent_cadenza_work_verified':False,'automatic_cadenza_publication_approved':False,
         'whole_score_accuracy':None,'remaining':['General sharp/natural/double accidental classification and scope',
          'Full pitch review of the second chromatic cadenza on Liszt p5',
          'New-work cadenza validation after code freeze','General measured tuplets vs free-cadenza semantics',
          'Cross-page state, no-digit octave continuation and 15ma','Whole-score independent pitch/rhythm ground truth']}
(ROOT/'evaluation-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
(ROOT/'round4/summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
def tr(values):return '<tr>'+''.join('<td>'+html.escape(str(v))+'</td>'for v in values)+'</tr>'
checks=''.join(tr([r['measure'],r['staff'],r['attacks_matched'],r['heads_matched'],r['expected_heads'],r['pitch_sequence_and_chords_exact']])for r in pitch['checks'])
cc=''.join(tr([r['condition'],r['passed'],r['source_heads'],r['voice_endpoints_equal']])for r in controls)
acc=''.join(tr([i,a['correct'],a['examples'],a['cases']['liebestraum3-p05']['correct'],24])for i,a in zip([1,2,3],accidentals))
report='''<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>跨谱识别 · 华彩重建第四轮</title>
<style>body{font:16px/1.7 system-ui,sans-serif;max-width:1180px;margin:42px auto;padding:0 24px;color:#18222d}h1{font-size:30px;line-height:1.3}h2{font-size:23px;margin-top:34px}table{border-collapse:collapse;width:100%;font-size:14px}td,th{border:1px solid #d9e0e6;padding:8px;text-align:left}th{background:#eef3f7}.notice{background:#fff0d8;border-left:5px solid #d17a00;padding:16px}.success{background:#eaf5ef;border-left:5px solid #278453;padding:16px}.scroll{overflow:auto}img{max-width:100%;border:1px solid #e0e5ea}a{color:#155ba7}code{background:#f1f3f6;padding:2px 4px}</style>
<h1>跨谱识别 · 华彩重建第四轮</h1><p>2026-11-11 · 实际印刷谱图、代码和独立人工源图参考</p>
<p class="success"><b>完成一个真实复杂华彩的可编辑重建候选：</b>李斯特《爱之梦》第 2 页末两系统，192 个华彩音符头及末尾 1 个接续音，共 193/193 音高与实际扫描核对一致；从基线 175 个音增加到 193 个，补回 18 个头。174 个错误 3:2 音符标记不再出现在重建段，源图五个休止符、左手中途换谱号及两条八度线边界均已核对。</p>
<p class="notice"><b>这是已人工核对的局部候选，不是通用问题完成。</b>该谱页早已用于开发，不是独立留出集；原图前一小节的六音上行前缀未纳入本次逐音准确率，其他小节也未逐音验收。第二段密集半音华彩仍有升号／还原号误识别，候选不自动发布。保留自由华彩记谱，不推断固定演奏秒数。</p>
<h2>真实谱图与逐音核对</h2><img src="../reuse-validation/liebestraum3-p02-detail.png" alt="实际谱图中的双音华彩、指法与变音号">
<p>由实际单连梁、符干、音符头建立原图事件图；6 个粘连双音块通过掩膜与原图墨迹双重证据拆开。新代码不要求上行八度、固定音程或已知音符计数，不读取人工参考。将真实降号作用按书写谱表、八度及小节延续，避免后续音被无证据还原。</p>
<div class="scroll"><table><tr><th>识别局部小节</th><th>谱表</th><th>攻击次数</th><th>匹配音符头</th><th>原图音符头</th><th>音序与和弦</th></tr>'''+checks+'''</table></div>
<p>首系统右手：四分休止后 28 次双音；左手：2 个八分音符、四分休止、换高音谱号后 26 次单音。末系统两手各 36 次攻击，右手双音，左手单音；末尾右手两个四分休止（第二个带延长记号）及 D5（还原）的四分接续音，左手附点二分休止。记谱占位终点分别为 15 和 21 个四分单位，<b>仅用于编码书写顺序，不是演奏时长</b>。</p>
<h2>导出与显示</h2><p>候选为 MusicXML 4.0，通过官方本地 XSD。恢复单连梁八分小音符、正确和弦与声部起点、换谱号和八度线；八度线遵循 MusicXML 音高数据保留实响、方向表示书写移位的语义。原图以外音符保持原模型结果。修复了部分导入器因每个和弦音重复写 beam 而吞音的问题：只在攻击根音上写连梁。</p>
<p><a href="round4/liebestraum3-p02.candidate.musicxml">整页候选 MusicXML</a> · <a href="round4/previews/cadenza-excerpt.musicxml">已核对片段 MusicXML</a> · <a href="round4/cadenza-verification.json">逐音与结构验证</a></p>
<img src="round4/previews/cadenza-1.png" alt="重建导出渲染，仅用于检查布局，不作为原谱准确证据"><p>上图为导出布局检查，不用于替代真实扫描核对。Verovio 导入无报错，两系统音符均可见。</p>
<h2>新增反证及普通谱页筛查</h2><p>五项完整重建反证通过：删除降号会改变变音作用并暴露复核项；删除真实八度数字后不再产生升八度；删除长连梁后不重建该段；删除真实休止后双手占位不齐并进入复核；图像、谱线、头、模型坐标及掩膜映射一起平移后音序不变。</p>
<div class="scroll"><table><tr><th>反证</th><th>通过</th><th>当次候选头数</th><th>占位终点相等</th></tr>'''+cc+'''</table></div>
<p>删降号测试导致 216 个候选头，说明缺失符号还会扰动检测，本测试仅证明推理确实依赖原图证据；不代表对损坏图像完全稳健。最终候选保留复核状态。另在《月光》4 页及舒曼 4 页普通谱面上测试，8/8 未错误选择自由华彩段；这些已用过的谱页属于控制回归，不是新作品独立准确率。</p>
<h2>未解决的第二段华彩与变音分类实验</h2><p>相同入口在《爱之梦》第 5 页发现另一段两手各 48 次单音的密集华彩并生成候选，但大量还原／升号与延续仍未核准；不能称该段成功。图像补全与音高准确是两个不同验收条件。</p>
<img src="probe/p5-chromatic-first.png" alt="第二段半音华彩的真实还原、降号与升号">
<p>增加独立的小型变音记号分类实验，仅用 Bravura、Leland 通用字体合成训练，未将两页原图用于训练。字体许可与来源哈希随源码保留。根据开发观察增加和弦、前音变音、指法、加线及连梁干扰，逐轮在实际窗口检验：</p>
<table><tr><th>实验</th><th>真实窗口匹配</th><th>窗口总数</th><th>半音段匹配</th><th>半音段总数</th></tr>'''+acc+'''</table>
<p>最新 210/216 仍有高置信度误判；合成验证接近满分不能证明真实可用。这 216 个窗口来自已检查的两页，也不是新作品基准。分类器<b>没有接入自动修复</b>。</p>
<p>同时实际运行本地 Audiveris 并提取其 <code>alter</code> 原图符号，在相同窗口按谱表和像素对应比较：193/216；密集半音段仅 11/24。此结果仅比较所选符号定位与类别，不代表 Audiveris 全谱性能，也未自动合并不一致答案。</p>
<h2>已有结果回归</h2><p>八度数字现在优先采用同一物理点线上的双孔真实 8，避免指法 3 抢占作用范围；开口 8 还要求宽高几何约束。29 个旧外部页重新测试，先前 64 个已核准八度改音全部保留，发布事件与第三轮逐项一致；30/30 八度反证通过。原 Op.53 14 页回归依旧为 51/51 抽查组、四段 242/242 音符、自由华彩和 XSD 通过。</p>
<h2>本地复跑</h2><p><code>run_free_cadenza.py --case ... --masks ... --out ...</code> 在已有原始识别上重建；也可用 <code>--pdf ... --pages ... --out ...</code> 先识别新 PDF。输出必须为空目录。每页保存输入哈希、模型符号、增强几何、连梁图、源图事件、候选 MusicXML、审计与代码身份；原文件不覆盖。新入口始终标记候选未自动批准。</p>
<p><a href="README.md">运行说明</a> · <a href="evaluation-summary.json">当前结构化结论</a> · <a href="round4/reconstruction-controls-final/results.json">重建反证</a> · <a href="round4/ordinary-page-controls/results.json">普通谱页回归</a> · <a href="accidental-cnn/experiment3/real-evaluation.json">变音分类真实测试</a> · <a href="accidental-cnn/audiveris-probe/glyph-comparison.json">Audiveris 符号对比</a> · <a href="report-round3.html">前轮报告</a></p>
<p>仍需解决：通用临时变音与复原记号、一对一漏／多音诊断、新作品冻结验证、真实连音组与自由华彩语义区分、跨页状态及全谱独立标注。上述通用目标保持未完成。</p></html>'''
(ROOT/'report.html').write_text(report,encoding='utf-8')
print(json.dumps({'cadenza_verified':193,'restored_heads':18,'reconstruction_controls':5,'ordinary_controls':8,
                  'octave_regression_pages':29,'prior_verified_octave_changes_preserved':64,
                  'accidental_real_windows_correct':accidentals[-1]['correct'],'general_goal_complete':False}))
