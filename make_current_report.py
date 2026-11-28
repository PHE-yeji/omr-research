"""Publish current evidence while retaining unsuccessful earlier rounds."""
import html,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def load(p):return json.loads((ROOT/p).read_text())
development=load('round3/verification.json');heldout=load('heldout-round3/verification.json')
controls=load('controls-heldout-round3/results.json');regression=load('regression-op53-round3/verification.json')
rhythm=load('rhythm/verification.json');rows=load('round3/results.json')
assert len(controls)==12 and all(x['passed'] for x in controls)
assert development['source_checked_published_changes']==24 and heldout['source_checked_changes']==40
assert regression['old_checks_passed']==51 and regression['all_cadenza_pitches_matched']==242
for source,target in [('report.html','report-round2.html'),('evaluation-summary.json','evaluation-summary-round2.json')]:
    if not (ROOT/target).exists():shutil.copy2(ROOT/source,ROOT/target)
summary={'status':'partial_generalization_verified_octaves_only','general_goal_complete':False,
         'other_works':11,'other_selected_pages':29,'full_works_verified':False,
         'development':{'pages':21,'candidate_changes':development['candidate_changes'],
                        'published_and_source_checked_changes':24,'exact_generator_replay_notes':development['replay_notes']},
         'new_work_frozen_round':{'pages':8,'works':3,'published_and_source_checked_changes':40,
                                 'unresolved_pages':heldout['unresolved_pages'],'frozen_code_unchanged':True},
         'total_source_checked_published_octave_changes':64,
         'development_evidence_controls':[18,18],'new_work_evidence_controls':[12,12],
         'original_op53_regression':{'pages':14,'selected_checks':[51,51],'four_cadenza_heads':[242,242]},
         'rhythm_graph':rhythm,'whole_score_accuracy':None,
         'unresolved':['General arbitrary cadenza rhythm/voice/measure reconstruction is not implemented in MusicXML',
                       'Unmatched and ambiguous notes still block incomplete spans',
                       'Cross-page octave state and no-digit continuation, 15ma, broader accidental/clef handling',
                       'Full independent pitch/rhythm ground truth and broader new-score coverage']}
(ROOT/'evaluation-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
def tr(values):return '<tr>'+''.join('<td>'+html.escape(str(v))+'</td>' for v in values)+'</tr>'
table=''.join(tr([x['id'],x['candidate_modified'],x['published_modified'],x['review'],x['status']]) for x in rows)
newtable=''.join(tr([x['work'],x['page'],x['candidate_changes'],x['published_changes'],x['changed_pitches_source_checked'],x['status']]) for x in heldout['pages_detail'])
report='''<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>跨谱识别实测 · 第三轮</title>
<style>body{font:16px/1.7 system-ui,sans-serif;max-width:1180px;margin:42px auto;padding:0 24px;color:#18222d}h1{font-size:30px;line-height:1.3}h2{font-size:23px;margin-top:34px}p{max-width:1000px}table{border-collapse:collapse;width:100%;font-size:14px}td,th{border:1px solid #d9e0e6;padding:8px;text-align:left}th{background:#eef3f7}.notice{background:#fff0d8;border-left:5px solid #d17a00;padding:16px}.success{background:#eaf5ef;border-left:5px solid #278453;padding:16px}.scroll{overflow:auto}img{max-width:100%;border:1px solid #e0e5ea}a{color:#155ba7}code{background:#f1f3f6;padding:2px 4px}</style>
<h1>跨谱识别实测 · 第三轮</h1><p>2026-11-11 · 本地源码与真实印刷谱图测试</p>
<p class="success"><b>已取得可复用的局部八度修复证据：</b>其他作品中共 64 个自动采纳的八度改音，已全部对照实际扫描核对。24 个来自开发集，40 个来自代码冻结后的新作品测试。所有这些修改仅改变八度，未修改音符数量、节奏、声部或临时变音值。</p>
<p class="notice"><b>通用目标仍未完成。</b>这不是全谱准确率，也没有证明任意华彩不漏音且节奏全对。其余候选包含未解决的对齐问题，仍被保留为复核材料。跨页状态和一般华彩节奏重建尚未实现。</p>
<h2>本轮实际解决了什么</h2><p>旧算法在原图中删除真实的 8 后，仍把指法 5 的一个微小扫描孔洞当作八度数字的孔洞。现在孔洞须达到字形面积比例要求；原有失败反证通过，真实斜体开口 8 也保留。</p>
<p>此前 MusicXML 与模型符号只能按重复音出现次序猜测关联。现在重放实际 homr 生成器，在和弦排序和声部重排过程中保留来源编号，只有重放音符的音高、声部、时值、起点、谱号等全部与原文件一致才接受身份。21 页共 8,735 个音符通过身份重放验证；这是出处对应证据，不是 8,735 个音符识别正确。</p>
<p>原图定位改成音符与独立分割音符头的一对一分配，允许未匹配项并记录替代方案差距，避免多个音符重复使用同一音符头；整段若还有未匹配音符头或定位歧义，则保持原结果。</p>
<h2>开发集：两个实际修复片段</h2><p>肖邦 Op.44 第 3 页的 10 次八度双音，共 20 个改音；Op.9 No.3 第 14 页结尾 4 个音。24/24 已根据真实图像逐音核对。推理不读取人工音名参考。</p>
<img src="probe/op44-octave-source.png" alt="Op44真实八度线及10次双音"><p>Op.44 原始八度范围内：F、G、A、B♭、C、D♭、F、D♭、C、B♭，各为八度双音；G、A 的还原记号与调号也参与人工核对。</p>
<img src="probe/noct3-accepted-1.png" alt="Op9 No3真实结尾八度线"><p>Op.9 No.3 末四音书写为 F♯5、B5、C♯6、D6，八度线后实响为 F♯6、B6、C♯7、D7。</p>
<h2>冻结代码后再换新谱</h2><p>新增李斯特《钟》及舒曼 Op.12 No.1、No.2，共 8 个选定谱页。代码及入口在推理前冻结，推理后未修改。8 页全部完成，候选与发布文件通过 XSD。不是三首全曲验收。</p>
<div class="scroll"><table><tr><th>作品</th><th>PDF页</th><th>候选改音</th><th>采纳改音</th><th>原图核对</th><th>页状态</th></tr>'''+newtable+'''</table></div>
<p>《钟》第 9 页采纳 16 个改音，第 15 页采纳 24 个改音，共 40/40 与原图核对一致。5 页仍有待复核范围；部分范围成功并不等于整页通过。舒曼页面未改音也不代表基线全部正确。</p>
<img src="probe/heldout-liszt-p9-accepted.png" alt="新谱钟第9页原始八度线、半音音阶与终止钩"><p>第 9 页范围包含还原、升号、重升号；仅修正八度，原有时值预测保留，并未宣称节奏正确。</p>
<img src="probe/heldout-liszt-p15-accepted.png" alt="新谱钟第15页原始八度线与八组三音和弦">
<h2>证据反证</h2><p>开发样本 18/18、新作品 12/12 通过：删除八度数字、点线或终止钩后不再改音；移除音符头或模型坐标后不再改音；图像、谱线、音符头及模型坐标一起平移后改音集合保持一致。反证只能排除所测失败模式，不能代替完整准确率。</p>
<h2>华彩：已改进原图音符图结构，节奏尚未写回</h2><p>独立模块不限制音程、升降轮廓或每次音符数量，按真实连梁、符干、音符头连通关系建立图。发现李斯特《爱之梦》第 2 页有 6 个分割粘连块，每块实际上是两个清楚可见的音符头。现在同时要求分割掩膜有两个实质区域、原图两个中心有墨迹且中间有收窄，再拆分；不按预期计数补音。</p>
<img src="rhythm/split-source-evidence.png" alt="六个真实双音粘连块的原图核对"><p>人工数图核对：第一系统右手华彩 28 次攻击、56 个音符头；最后系统右手三组连梁共 36 次攻击、72 个音符头。新图结构与计数一致。删除一个原图音符头时对应拆分不成立，删除实际连梁时长连梁不成立，整体平移计数一致，3/3 反证通过。</p>
<p class="notice">该图结构仍是诊断输出：没有恢复完整变音号、上下手同步、跨小节或跨系统语义，因此没有将这些图结构写成已核准 MusicXML。原模型的错误 3:2 仍未通用修复。保留用户选择：自由华彩记谱，不虚构固定连音比例或演奏秒数。</p>
<h2>原 Op.53 回归</h2><p>新增代码经原 14 页发布层验证，原 51/51 抽查组、四段华彩 242/242 音符、自由华彩记谱及全部 14 页 XSD 仍通过。不能扩大解释成整首其余音符逐音核准。</p>
<h2>21 页开发结果</h2><div class="scroll"><table><tr><th>谱页</th><th>候选改音</th><th>采纳改音</th><th>待复核音</th><th>状态</th></tr>'''+table+'''</table></div>
<h2>复跑与证据位置</h2><p><a href="README.md">本地运行说明</a> · <a href="evaluation-summary.json">当前结构化结论</a> · <a href="round3/verification.json">开发集核对</a> · <a href="heldout-round3/verification.json">新作品核对</a> · <a href="controls-round3/results.json">开发反证</a> · <a href="controls-heldout-round3/results.json">新作品反证</a> · <a href="rhythm/verification.json">华彩图结构核对</a> · <a href="regression-op53-round3/verification.json">原谱回归</a> · <a href="report-round2.html">保留第二轮失败结果</a></p>
<p>模型仍是同一 homr checkpoint509；原 homr checkout 和源 PDF 不变。新作品来源与 SHA256 在 <a href="heldout-round3-input/sources.json">sources.json</a>；推理前代码身份在 <a href="heldout-round3-plan.json">冻结清单</a>。推理模块不读取 reference 目录。</p></html>'''
(ROOT/'report.html').write_text(report,encoding='utf-8')
print(json.dumps({k:v for k,v in summary.items() if k!='rhythm_graph'},ensure_ascii=False,indent=2))
