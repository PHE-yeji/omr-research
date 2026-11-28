"""Publish source-checked development64 and independent septuplet failure."""
import json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def read(p):return json.loads((ROOT/p).read_text())

def main():
    for name in ['report.html','evaluation-summary.json']:
        target=ROOT/name.replace('.html','-round7.html').replace('.json','-round7.json')
        if not target.exists():shutil.copy2(ROOT/name,target)
    controls=read('round8/evidence-controls/results.json');ordinary=read('round8/ordinary-final/results.json')
    result={'status':'short_beam_cadenza64_source_checked_real_septuplet_new_work_failed',
       'general_goal_complete':False,'automatic_publication_approved':False,
       'verified_development_run':read('round8/nocturne64-verification.json'),
       'previous_source_checked_development_pitches_preserved':[193,96,47],
       'total_selected_development_pitches':400,'whole_score_accuracy_claimed':False,
       'actual_candidate_tests':read('round8/checks-run1/results.json'),
       'ordinary_pages_no_free_cadenza_selection':{'passed':sum(x['passed']for x in ordinary),'total':len(ordinary)},
       'actual_evidence_controls':controls,'controls_passed':sum(x['passed']for x in controls),'control_total':len(controls),
       'actual_reusable_entrypoint_matches_verified_candidate':True,
       'frozen_new_work_test':read('round8/new-work/frozen-test-evaluation.json'),
       'previous_erase_clef_control_gap_still_unresolved':True,
       'remaining':['Real printed tuplet digits and ratios','Complete prefix chord and accompaniment accuracy',
             'Source-pixel clef validation','Irregular/ossia system layout and missing staff handling',
             'Cross-page octave state and15ma','Independent whole-score source annotation',
             'Complete new rhythm-entrypoint regression on original Op53 14 pages']}
    (ROOT/'evaluation-summary.json').write_text(json.dumps(result,indent=2));(ROOT/'round8/evaluation-summary.json').write_text(json.dumps(result,indent=2))
    content='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>通用识谱实验 · 第八轮</title>
<style>body{margin:0;background:#f3f5f7;color:#172435;font:16px/1.75 "Microsoft YaHei",sans-serif}main{max-width:1130px;margin:40px auto;padding:32px;background:white;border-radius:16px}h1{margin:0 0 8px;font-size:30px}h2{margin-top:28px;font-size:22px}p{margin:10px 0}table{width:100%;border-collapse:collapse}td,th{text-align:left;border-bottom:1px solid #dce3e9;padding:12px}th{background:#eaf1f6}.status{padding:15px;background:#fff2d9;border-left:5px solid #c68114}a{color:#075c94}img{max-width:100%;height:auto;border:1px solid #d7e0e7;border-radius:8px}.small{font-size:14px;color:#516176}code{background:#eff3f6;padding:2px 5px}li{margin:6px 0}</style><main>
<h1>通用识谱实验 · 第八轮</h1><p class="small">2026-11-11 · 四音短梁、真实短终止钩、跨行八度／变音状态、独立新作连音失败</p>
<p class="status"><strong>目标仍未完成。</strong>此前失败的Op9 No2末尾64音现已完整源图核准，旧193、96、47片段保持。这是开发样本修复；冻结后新增Op27 No2测试仍暴露真实七连音漏识别，不能宣称通用满分。</p>
<h2>此前60/64的华彩，现已恢复64/64</h2><p>肖邦《夜曲》Op9 No2，Mutopia版本最后两系统右手华彩。原图与作者评估源码交叉核对，推理只读取图像／分割／模型坐标，不读取音名参考或作者源码。</p>
<table><tr><th>核对项目</th><th>实际结果</th><th>范围</th></tr>
<tr><td>音符头与音高</td><td>64/64，唯一源图头，无重复</td><td>补回原解码器漏掉的一整组四音</td></tr>
<tr><td>书写时值</td><td>前60个十六分，末4个八分，64/64</td><td>由原图双梁／单梁决定，不虚构连音比</td></tr>
<tr><td>跨系统8va</td><td>前60音高八度，末4音正确结束</td><td>真实末端短钩确认，前两行续接得到验证</td></tr>
<tr><td>变音延续</td><td>行间模型分小节不截断自由华彩状态</td><td>书写音区与八度作用分开，避免跨语义误传播</td></tr>
<tr><td>可复用入口</td><td>实际入口输出与核准候选逐字节一致</td><td>前置和弦、伴奏仍是未全面核准的基线</td></tr></table>
<p><a href="round8/nocturne64-verification.json">64音逐项验收</a> · <a href="round8/previews/nocturne64-excerpt.musicxml">可编辑片段（含未核准前置／伴奏）</a> · <a href="round8/runner-nocturne/manifest.json">实际入口记录</a> · <a href="reference/nocturne-op9-no2-cadenza64-manual-author-source.json">评估侧原图参考</a></p>
<img src="round8/previews/nocturne64-1.png"><p class="small">真实MusicXML渲染。图像仅显示布局；正确性来自逐音与书写值核对。自由华彩时值是记谱占位，不宣称演奏秒数。</p>
<h2>代码层面解决了什么</h2><ul>
<li>全局Hough投票会漏短倾斜梁。新增未覆盖音头附近的局部笔画搜索，仍须通过真实粗笔画和符干路径验证。</li>
<li>允许四攻击短梁组；按同小节、声部与已确认八度续行连接整段，短梁本身不自动证明自由华彩。</li>
<li>整组音符被模型漏掉时，只有左右独立匹配头同意小节、谱表和声部，才借用它们的位置上下文；新组的头与梁仍来自源图。</li>
<li>实际终止钩约半谱间高，原门槛拒绝。新模块验证窄竖钩与最后短线的真实连接，确认后再连接前几行。</li>
<li>组边界上一枚符干／梁角会被误当还原号，裁图边界现由前一物理符干限定。</li>
<li>变音状态同时保留书写音区及八度作用；跨自由华彩系统延续，同音高但不同书写／八度语义不混用。</li></ul>
<p>旧六个八度拥有脚本未修改，新终止钩验证位于 <code>rhythm/octave_spans.py</code>。原有源图、旧失败和代码快照保留，候选均未自动核准。</p>
<h2>真实像素控制与回归</h2><table><tr><th>控制</th><th>实测</th></tr>
<tr><td>源图及全部几何整体平移</td><td>64音相同</td></tr><tr><td>擦掉真实终止钩，保留模型答案</td><td>三行均不再确认八度作用</td></tr>
<tr><td>擦掉前置C降号真实像素</td><td>后面依赖其作用的音高改变</td></tr><tr><td>擦掉漏识别四音组的实际梁</td><td>只剩60音，没有按重复旋律或计数补答案</td></tr>
<tr><td>旧193、96、47已核准片段</td><td>音高／书写值／声部回归通过</td></tr><tr><td>8个普通谱页</td><td>8/8未误选自由华彩；重跑新物理beam检测和新build</td></tr></table>
<p>原Op53此前51/51与242/242核准产物保留；本轮未将新节奏入口完整跑完原14页，不能拿旧结果替代完整回归。第七轮擦谱号反证失败也仍未解决。</p>
<p><a href="round8/evidence-controls/results.json">4/4真实像素控制</a> · <a href="round8/checks-run1/results.json">五页候选和旧片段</a> · <a href="round8/cadenza47-regression.json">47音回归</a> · <a href="round8/ordinary-final/results.json">普通谱页</a></p>
<h2>冻结后的新作品：真实七连音仍失败</h2><p>另选未开发的肖邦《夜曲》Op27 No2，Mutopia版PDF末页。下载／选页和模型运行前冻结拥有代码与权重；运行后身份相同。原图末系统有两组七次双音攻击，印有7；作者评估源码也明确 <code>times 6/7</code>。</p>
<table><tr><th>项目</th><th>原谱</th><th>当前结果</th></tr><tr><td>双音攻击</td><td>14次、28个头</td><td>12次、24个头，漏4个</td></tr>
<tr><td>真实连音比例</td><td>7:6，每攻击3/14拍</td><td>没有比例标签，仍写普通1/4拍</td></tr><tr><td>自由记谱门槛</td><td>这里是有量连音</td><td>没有错误改成自由华彩，但原错误没有修复</td></tr></table>
<p>这次只有“未误选自由华彩”成立，音符与节奏验收失败；没有改动和XSD通过不能当成识别正确。此谱页已经用于失败诊断，之后再修改会把它视为开发样本。</p>
<img src="round8/new-work/last-page-preview.png"><p class="small">完整相关新谱页。末系统的两组七连音是本轮独立测试对象。</p>
<p><a href="round8/new-work/frozen-test-evaluation.json">新作品失败记录</a> · <a href="round8/new-work/frozen-before-new-work.json">推理前身份</a> · <a href="round8/new-work/source.json">PDF来源</a> · <a href="reference/op27-no2-last-two-septuplets-manual-author-source.json">原图／作者评估参考</a></p>
<h2>下一步</h2><p>识别真实连音数字与所属beam组，补回双音组漏头，再按实际7:6等比例组织多声部时钟；有量连音与自由华彩必须分开处理。继续补谱号像素核验、前置和弦／伴奏准确率、缺谱表／替代段布局和跨页八度状态。修复后冻结，在真正未开发作品上验证全段，而非只维护当前片段。</p>
<p><a href="report-round7.html">第七轮历史报告</a> · <a href="round8/evaluation-summary.json">本轮结构化结果</a></p></main></html>'''
    (ROOT/'report.html').write_text(content,encoding='utf-8');print(json.dumps({'development_selected_pitches':400,'new_work_rhythm_passed':False,'controls_passed':result['controls_passed'],'general_goal_complete':False}))

if __name__=='__main__':main()
