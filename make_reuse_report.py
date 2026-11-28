"""Evidence-based reusable-OMR checkpoint, with unsuccessful results retained."""
import html,json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT/'scripts'),str(ROOT.parent/'optimal-omr/scripts')]
from score_mapping import read_notes
from xml_events import analyze
def load(p):return json.loads((ROOT/p).read_text())
round1=load('round1/heldout-results.json');round2=load('round2/results.json')
controls=load('controls/results.json');regression=load('regression-op53/verification.json')
assert len(round1)==8 and all(x['completed'] and x['xsd_valid'] for x in round1)
assert len(round2)==21 and all(x['completed'] and x['xsd_valid'] for x in round2)
assert regression['old_checks_passed']==51 and regression['all_cadenza_pitches_matched']==242
expected=[('C',-1,7),('B',-1,6),('C',0,7),('A',0,6)]
checks=[]
paths=[('baseline',ROOT.parent/'reuse-validation/runs/nocturne-op9-2-p08/source.musicxml'),
       ('candidate',ROOT/'round2/nocturne-op9-2-p08.candidate.musicxml'),
       ('published',ROOT/'round2/nocturne-op9-2-p08.published.musicxml')]
for label,p in paths:
    notes=[n for n in read_notes(ET.parse(p).getroot()) if n['measure']==9 and n['staff']=='1' and n['grace']][:4]
    pitches=[(n['step'],n['alter'],n['octave']) for n in notes]
    checks.append({'stage':label,'actual':pitches,'expected':expected,'matched':sum(a==b for a,b in zip(pitches,expected)),'total':4})
liszt=[]
for stage,path in [('baseline',ROOT.parent/'reuse-validation/runs/liebestraum3-p02/source.musicxml'),
                   ('published',ROOT/'round2/liebestraum3-p02.published.musicxml')]:
    _,events=analyze(path)
    heads=[e for e in events if e['measure_index']==11 and e['staff']=='1' and e['onset'] in ['2/3','1'] and not e['rest']]
    liszt.append({'stage':stage,'selected_heads':len(heads),'spurious_three_to_two':sum(e['actual_notes']=='3' and e['normal_notes']=='2' for e in heads)})
summary={'scope':'8 other works / 21 selected pages; none are whole-score accuracy benchmarks',
         'ready_for_general_automatic_repair':False,'whole_score_accuracy':None,
         'original_op53_checks':[51,51],'original_cadenza_heads':[242,242],
         'round1_untuned':{'pages':8,'changes':sum(x['modified_notes'] for x in round1),
                         'known_failure':'Visible Op27 p9 octave spans missed; now a development sample'},
         'round2_development':{'pages':21,'candidate_changes':sum(x['candidate_modified'] for x in round2),
                               'published_changes':sum(x['published_modified'] for x in round2),
                               'xsd_valid_candidate_and_published_pairs':21},
         'manual_four_graces':checks,'liszt_rhythm_unresolved':liszt,
         'controls_passed':sum(x['passed'] for x in controls),'controls_total':len(controls),
         'control_failures':[x for x in controls if not x['passed']],
         'unresolved':['fingering 5 mistaken for 8 in digit-deletion control',
                       'ambiguous repeated-note/chord ordering and shared source heads',
                       'general cadenza beam/voice timing repair',
                       'cross-page/no-digit octave continuation and 15ma',
                       'full independent pitch/rhythm ground truth']}
assert [x['matched'] for x in checks]==[0,4,0]
(ROOT/'evaluation-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
def tr(vals):return '<tr>'+''.join('<td>'+html.escape(str(v))+'</td>' for v in vals)+'</tr>'
rows=''.join(tr([x['id'],x['spans'],x['candidate_modified'],x['published_modified'],x['review'],x['status']]) for x in round2)
report='''<!doctype html><html lang="zh"><meta charset="utf-8"><title>换谱复用实测</title>
<style>body{font:16px/1.65 system-ui,sans-serif;max-width:1200px;margin:40px auto;padding:0 24px;color:#17212b}h1{font-size:30px}h2{margin-top:32px}table{border-collapse:collapse;width:100%;font-size:14px}td,th{border:1px solid #dce2e8;padding:8px;text-align:left}th{background:#f1f4f7}.notice{padding:18px;background:#fff2dd;border-left:5px solid #d77d00}img{max-width:100%}code{background:#f2f4f6}a{color:#145fa3}</style>
<h1>换谱复用实测 · 2026-11-11</h1>
<p class="notice"><b>结论：流程可以复跑，识别改进尚未证明通用。</b> 原 Op.53 的 51/51 和 242/242 不代表其他谱也会全对。目前自动发布层在本轮外部测试中没有采纳任何候选改动；候选文件仅供研究复核。</p>
<h2>测试范围与独立性</h2>
<p>其他 8 首作品、21 个实际谱页：肖邦 Op.9 三首夜曲、Op.44 波兰舞曲、李斯特《爱之梦》第三首，共 13 页；加肖邦 Op.27 两首夜曲与德彪西《月光》，共 8 页。这里是选页测试，不是八首全曲逐音核验。</p>
<p>第一轮在推理前冻结代码，8 页均完成推理并通过 MusicXML XSD，但改音为 0，且漏掉 Op.27 末页可见的八度线。冻结代码和失败结果保存在 round1。修订后的第二轮使用同一页诊断，因此这些页不再是独立留出集。</p>
<h2>真实乐谱核对</h2>
<p>Op.9 No.2 PDF 第 8 页、识别局部第 9 小节，前四个华彩小音符的原始输出为 C♭6、B♭5、C6、A5。结合原图八度线，应为 C♭7、B♭6、C7、A6。新候选从 0/4 改为 4/4；由于整段仍有对齐疑点，发布层保留原输出，因此发布结果仍为 0/4。不能把候选局部正确宣传成整段成功。</p>
<img src="../reuse-validation/nocturne2-octave-evidence.png" alt="原始扫描中长八度线与华彩">
<p>李斯特第 2 页华彩：原输出前两组双音音高正确，但四个音仍带 3:2 标记；本轮没有修复其跨声部时值和对齐。八度修复不能代替节奏修复。</p>
<img src="../reuse-validation/liebestraum3-p02-detail.png" alt="李斯特实际谱页华彩连梁与指法">
<h2>反证测试</h2>
<p>两份真实谱图分别遮掉八度数字、点线、终止钩，移除音符头或模型坐标，并整体平移图像和几何坐标，共 12 项。11 项通过；失败项是 Op.9 No.2 在遮掉真正的 8 后，指法 5 被误当作八度数字，产生 7 个候选改动。发布层拦下这些改动。该失败尚未解决，说明不能让候选层直接覆盖正式结果。</p>
<h2>本轮代码改进与边界</h2>
<p>新增斜体开口 8 的形状检测、先上升再水平的点线追踪、粘连遮挡处理、由终止钩选择上下谱表、续行合并、重复候选去重。使用原图音符头核对书写音高，保留序号区分相同起点的装饰音。新增整段发布门槛：未解决的音符、共享音符头、对齐拒绝会阻止整段修改，续行作为一组处理。</p>
<p>这些保护条件是保守筛选，不是正确性证明。第二轮的 208 个候选改动没有全部人工核准；21 页正式输出改音数为 0。德彪西四页未触发改音仅能说明本轮未引入八度改动，不能说明原模型识别正确。</p>
<h2>21 页明细</h2><table><tr><th>谱页</th><th>候选线</th><th>候选改音</th><th>发布改音</th><th>待复核音</th><th>状态</th></tr>'''+rows+'''</table>
<h2>原谱回归</h2><p>原 Op.53 全 14 页重新运行新发布层，发布改音为 0。独立核对脚本确认 51/51 抽查组、四段华彩 242/242 音符、自由华彩记谱和全部 14 页 XSD 通过。该回归说明原结果保留，不代表整首 14 页其余音符已经逐音证明正确。</p>
<h2>可复跑入口</h2><p><code>run_heldout.py</code> 保留第一轮冻结测试入口；其冻结身份与现开发脚本不同，复现时应使用 round1/scripts，不能直接跳过哈希检查。<code>run_cached_suite.py</code> 在已有模型输出上复跑第二轮；<code>check_controls.py</code> 复跑反证；<code>regression_op53.py</code> 做原谱回归。环境使用 omr-research/.venv-comparison。</p>
<p>原始 homr、源 PDF 和旧验证代码保持原状。报告只描述局部可核验结果，不给出全谱识别准确率。后续重点是图像与音符的一对一匹配、指法与八度数字的可靠区分，以及任意音程华彩的连梁与跨手节奏重建。</p>
<p><a href="evaluation-summary.json">结构化结论</a> · <a href="round1/heldout-results.json">冻结第一轮结果</a> · <a href="round2/results.json">第二轮结果</a> · <a href="controls/results.json">反证测试</a> · <a href="regression-op53/verification.json">原谱回归</a></p></html>'''
(ROOT/'report.html').write_text(report,encoding='utf-8')
print(json.dumps(summary,ensure_ascii=False,indent=2))
