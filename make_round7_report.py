"""Publish bounded source checks and the frozen new-work failure together."""
import hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def read(name):return json.loads((ROOT/name).read_text())

def main():
    for name in ['report.html','evaluation-summary.json']:
        dest=ROOT/name.replace('.html','-round6.html').replace('.json','-round6.json')
        if not dest.exists():shutil.copy2(ROOT/name,dest)
    ordinary=read('round7/ordinary-final/results.json');controls=read('round7/evidence-controls/results.json')
    result={'status':'ledger_geometry_and_cross_staff_run47_source_checked_frozen_new_work_failed',
       'general_goal_complete':False,'automatic_publication_approved':False,
       'source_checked_development_run':read('round7/cadenza47-verification.json'),
       'previous_source_checked_development_pitches_preserved':[193,96],
       'new_total_selected_development_pitches':336,'not_full_score_accuracy':True,
       'actual_candidate_tests':read('round7/checks-run1/results.json'),
       'ordinary_pages_no_free_cadenza_selection':{'passed':sum(x['passed_no_free_cadenza_selection']for x in ordinary),'total':len(ordinary)},
       'actual_evidence_controls':controls,'control_passed':sum(x['passed']for x in controls),'control_total':len(controls),
       'frozen_new_work_test':read('round7/new-work/frozen-test-evaluation.json'),
       'new_work_diagnosis':{'four_note_beam_groups_excluded_by_minimum_attack_count':True,
            'long_cross_system_octave_line_not_applied':True,'baseline_only_run_heads':60,'source_expected_run_heads':64,
            'final_four_written_eighths_exported_as_16ths':True,'whole_score_accuracy_verified':False},
       'remaining':['Four-note beam groups and whole-system cadenza scope','Long and cross-system octave lines',
            'Real clef pixel validation; erase-clef control failed','Complete prefix chord pitch/rhythm reconstruction',
            'Subsequent alternating cross-staff system source checking','Whole-score independent reference annotation']}
    (ROOT/'evaluation-summary.json').write_text(json.dumps(result,indent=2));(ROOT/'round7/evaluation-summary.json').write_text(json.dumps(result,indent=2))
    content='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>通用识谱实验 · 第七轮</title>
<style>body{margin:0;background:#f3f5f7;color:#172435;font:16px/1.75 "Microsoft YaHei",sans-serif}main{max-width:1130px;margin:40px auto;padding:32px;background:white;border-radius:16px}h1{margin:0 0 8px;font-size:30px}h2{margin-top:28px;font-size:22px}p{margin:10px 0}table{width:100%;border-collapse:collapse}td,th{text-align:left;border-bottom:1px solid #dce3e9;padding:12px}th{background:#eaf1f6}.status{padding:15px;background:#fff2d9;border-left:5px solid #c68114}a{color:#075c94}img{max-width:100%;height:auto;border:1px solid #d7e0e7;border-radius:8px}.small{font-size:14px;color:#516176}code{background:#eff3f6;padding:2px 5px}li{margin:6px 0}</style><main>
<h1>通用识谱实验 · 第七轮</h1><p class="small">2026-11-11 · 加线真实笔画、跨谱表共享声部、冻结后的新作品失败</p>
<p class="status"><strong>通用目标仍未完成。</strong>新完成一个47音跨谱表华彩的源图逐音核对；此前193音与96音片段保持。冻结当前实现再测新的《夜曲》谱页，未修复其64音华彩，不能把开发片段满分当成通用成功。</p>
<h2>这轮修好了哪一段</h2>
<p>《匈牙利狂想曲2》PDF第5页 quasi cadenza 的完整长上行片段，47/47音高与实际原图一致。它已用于本轮开发，不是独立留出。范围不含前置和弦本身的识别验收，也不含下一系统交替华彩。</p>
<table><tr><th>原图项目</th><th>本轮结果</th><th>边界</th></tr>
<tr><td>47枚真实音头及顺序</td><td>47/47，源图位置逐个对应</td><td>每枚头只导出一次，无重复充数</td></tr>
<tr><td>跨上下谱表的声部</td><td>47音保持同一逻辑声部；35个在下谱表、12个在上谱表</td><td>谱表切换不重置名义时钟</td></tr>
<tr><td>实际三条连梁</td><td>32分书写值；完整begin/continue/end</td><td>仅自由记谱占位，不推断3:2或演奏秒数</td></tr>
<tr><td>左手换高音谱号</td><td>按局部谱号解读，后续高音不再错误套低音谱号</td><td>谱号位置仍由模型提供，擦谱号反证尚未通过</td></tr>
<tr><td>实际升、重升、还原及延续</td><td>B2真实还原；前置和弦的B♯4影响第35个音</td><td>none不当成natural；仍存在unknown待复核</td></tr></table>
<p><a href="round7/cadenza47-verification.json">47音逐项验收</a> · <a href="reference/rhapsody2-p5-cadenza47-manual.json">原图人工参考</a> · <a href="round7/previews/rhapsody-cadenza47-excerpt.musicxml">可编辑片段（含未核准的基线前置和弦）</a></p>
<img src="round7/previews/rhapsody47-trimmed.png"><p class="small">候选实际MusicXML渲染，仅裁空白页边，跨谱表连梁与换谱号可见。渲染只检查布局；47音正确性由源图逐音核对证明。前置和弦仍属基线。</p>
<h2>加线区的改进基于真实笔画</h2><p>旧算法从五条谱线等距外推，在某些扫描加线区累计偏移。本轮新模块读取头下／头上的实际短加线，用至少两条独立笔画拟合局部音级位置。Rhapsody2第2页高部发现3个相差一音级的错误；改动来自实际加线，不读音阶答案。旧《爱之梦》核准片段未改音。</p>
<img src="round6/ledger-detail.png"><p class="small">源图加线局部：实际加线间距与五线谱外推有差异。擦掉用于拟合的真实加线后，修正不再成立，控制通过。</p>
<h2>冻结代码后的新作品：没有通过</h2>
<p>新输入为肖邦《夜曲》Op.9 No.2的Mutopia版本第3页。下载、选页和推理前冻结了拥有代码与权重，推理后身份不变。只把PDF图像提供给推理；作者LilyPond源码在评估侧下载并与实际谱页交叉阅读。</p>
<table><tr><th>项目</th><th>实际发现</th></tr><tr><td>原谱华彩</td><td>64音，60个16分音符与末4个8分音符；含跨系统8va</td></tr>
<tr><td>当前入口</td><td>没有选中任何华彩小节，原始基线保留</td></tr>
<tr><td>音符数量</td><td>基线所选段60音，原谱64音，漏一组四音</td></tr>
<tr><td>八度／变音</td><td>长8va未应用，若干A还原／降A及末尾降C有错</td></tr>
<tr><td>末4音时值</td><td>原谱8分，基线写成16分</td></tr>
<tr><td>原因</td><td>多数真实连梁只有4个攻击，被至少8次的组门槛排除；跨系统长八度线仍不支持</td></tr></table>
<p>没有改动和XSD有效都不算音乐通过。此页在本轮诊断后转为开发失败样本，后续改进不能继续称它独立留出。</p>
<img src="round7/new-work/last-page-preview.png"><p class="small">新作品的实际完整相关页，末尾两系统显示多组四音短连梁与长8va。</p>
<p><a href="round7/new-work/frozen-test-evaluation.json">冻结测试失败记录</a> · <a href="round7/new-work/frozen-before-new-work.json">推理前身份</a> · <a href="round7/new-work/source.json">PDF来源</a> · <a href="reference/nocturne-op9-no2-cadenza64-manual-author-source.json">独立评估参考</a></p>
<h2>防止只对当前片段有效的检查</h2><table><tr><th>检查</th><th>结果</th></tr>
<tr><td>原图和全部几何坐标整体平移</td><td>通过，47音及物理谱表／逻辑声部保持</td></tr>
<tr><td>擦掉前置B♯实际像素，保留模型答案</td><td>通过，第35音不再保留该升号作用</td></tr>
<tr><td>擦掉实际加线锚点，保留音头</td><td>通过，加线音级修正消失</td></tr>
<tr><td>擦掉真实换谱号，保留模型谱号token</td><td>失败，结果仍相同：缺少谱号像素核验</td></tr>
<tr><td>旧193+96个已核准事件</td><td>逐项保持音高、时值、和弦、休止、起点</td></tr>
<tr><td>8页普通谱页</td><td>8/8未误选自由华彩；不是整页音高满分</td></tr></table>
<p>原Op.53此前51/51、242/242核准产物保留，六个旧八度拥有脚本身份不变。本轮未把新完整节奏入口重新跑完其14页，不能以此声称新流水线整体通过原测试。</p>
<p><a href="round7/evidence-controls/results.json">真实像素反证</a> · <a href="round7/ordinary-final/results.json">普通谱页</a> · <a href="round7/checks-run1/results.json">四页候选与旧片段回归</a> · <a href="report-round6.html">第六轮历史</a></p>
<h2>下一步</h2><p>先支持由多组四音短连梁组成的完整华彩范围，并处理长线、无重复数字续行和跨系统8va；补充真实谱号像素验证。继续完整保留前置和弦、伴奏声部和华彩前后的变音作用。改进后再冻结，用新的未开发作品逐音验证完整音高和记谱时值。</p>
</main></html>'''
    (ROOT/'report.html').write_text(content,encoding='utf-8')
    print(json.dumps({'selected_development_source_checked':336,'new_work_full_success':False,'general_goal_complete':False}))

if __name__=='__main__':main()
