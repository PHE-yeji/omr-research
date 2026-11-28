"""Report measured tuplet source evidence and independent mixed-voice failure."""
import json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def read(p):return json.loads((ROOT/p).read_text())

def main():
    for name in ['report.html','evaluation-summary.json']:
        target=ROOT/name.replace('.html','-round8.html').replace('.json','-round8.json')
        if not target.exists():shutil.copy2(ROOT/name,target)
    controls=read('round9/evidence-controls-final/results.json');ordinary=read('round9/ordinary-final/results.json')
    result={'status':'printed_measured_tuplet28_source_checked_independent_partial_voice_triplets_failed',
      'general_goal_complete':False,'automatic_publication_approved':False,
      'verified_development_measured_tuplets':read('round9/septuplet-final-verification.json'),
      'previous_source_checked_development_pitches_preserved':[193,96,47,64],
      'selected_source_checked_development_pitches':428,'whole_score_accuracy_claimed':False,
      'actual_candidates':read('round9/checks-final/results.json'),
      'ordinary_no_false_free_cadenza':{'passed':sum(x['no_false_free_cadenza_selection']for x in ordinary),'total':len(ordinary)},
      'final_evidence_controls':controls,'controls_passed':sum(x['passed']for x in controls),'controls_total':len(controls),
      'previous_failed_digit_erasure_test_preserved':'round9/evidence-controls/results.json',
      'actual_reusable_entrypoint_matches_verified_candidate':True,
      'independent_new_work':read('round9/new-work/frozen-test-evaluation.json'),
      'remaining':['Partial-measure tuplets and cross-staff handoffs','Actual time-signature recognition;6/8 retained as baseline3/4',
        'Clef pixels, prefix/accompaniment whole accuracy','Irregular staff layout and cross-page octave state',
        'Original Op53 new full entrypoint14-page regression and independent whole-score annotation']}
    (ROOT/'evaluation-summary.json').write_text(json.dumps(result,indent=2));(ROOT/'round9/evaluation-summary.json').write_text(json.dumps(result,indent=2))
    html='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>通用识谱实验 · 第九轮</title>
<style>body{margin:0;background:#f3f5f7;color:#172435;font:16px/1.75 "Microsoft YaHei",sans-serif}main{max-width:1130px;margin:40px auto;padding:32px;background:white;border-radius:16px}h1{margin:0 0 8px;font-size:30px}h2{margin-top:28px;font-size:22px}p{margin:10px 0}table{width:100%;border-collapse:collapse}td,th{text-align:left;border-bottom:1px solid #dce3e9;padding:12px}th{background:#eaf1f6}.status{padding:15px;background:#fff2d9;border-left:5px solid #c68114}a{color:#075c94}img{max-width:100%;height:auto;border:1px solid #d7e0e7;border-radius:8px}.small{font-size:14px;color:#516176}code{background:#eff3f6;padding:2px 5px}li{margin:6px 0}</style><main>
<h1>通用识谱实验 · 第九轮</h1><p class="small">2026-11-11 · 实际数字、连梁与伴奏共同支持有量连音；保留新作品失败</p>
<p class="status"><strong>目标仍未完成。</strong>此前失败的两组双音七连音已恢复28/28音头及精确7:6时值；旧四段400音保持。冻结后新的《第一阿拉伯风格曲》12音音高正确，三连音节奏仍错误，说明部分小节／双手接续尚未覆盖。</p>
<h2>真实七连音，已经有独立的有量路径</h2><p>肖邦Op27 No2末页两组七次双音攻击：原始图像与分割图中已有完整28个头，是解码器每组漏最后一次双音。新方案从实际连梁和符干写回这些真实头，不按“应该有七个”补音。</p>
<table><tr><th>证据／核对</th><th>实际结果</th><th>边界</th></tr>
<tr><td>两个印刷数字</td><td>各自识别为7</td><td>通用字体模板，不取本谱裁图当模板，不按音数分类</td></tr>
<tr><td>物理连梁／音符</td><td>两组各7次攻击、每次双音，28/28音高</td><td>每头唯一，完整保留和弦关系</td></tr>
<tr><td>正常音符数量</td><td>左手对应两组各6次十六分攻击</td><td>原图梁组＋小节总长共同支持正常数6</td></tr>
<tr><td>有量时值</td><td>7:6，每攻击3/14拍，两组总长3拍</td><td>MusicXML time-modification与tuplet标签，保留正常字号</td></tr>
<tr><td>第二组8va</td><td>正确高八度</td><td>实际终止钩方向纠正了误归到上个系统的八度线</td></tr>
<tr><td>未重建左手</td><td>原12个事件的音高、起点、时值、变音号完全保留</td><td>保留不等于左手识别全部正确</td></tr></table>
<p>原谱拍号是6/8；基线误为同长度3/4，本轮保留它，尚未恢复拍号写法。28音及其7:6时值正确不能宣称整小节全部记谱正确。</p>
<p><a href="round9/septuplet-final-verification.json">逐音／和弦／比例验收</a> · <a href="round9/previews/op27-septuplets-source-checked-excerpt.musicxml">可编辑有量连音片段</a> · <a href="round9/runner-op27/manifest.json">实际入口结果</a></p>
<img src="round9/previews/septuplets-1.png"><p class="small">实际MusicXML渲染：正常字号、两处7、第二组8va。显示的3/4仍来自基线；原谱6/8写法未恢复。图只用于布局检查，精确时值和音高由原图与结构化事件核对。</p>
<h2>可复用代码与范围</h2><ul><li><code>tuplet_digits.py</code> 在beam外侧读实际孤立数字，使用Bravura／Leland和斜体文字的通用模板；文字是竞争类别，邻接词语被排除。</li>
<li><code>measured_tuplets.py</code> 要求同小节完整声部、真实数字与攻击数一致、书写梁数一致，并有另一手实际beam正常数及meter相符；不满足时留待复核。</li>
<li><code>--measured-tuplets</code> 可选开启有量重建；有量比例不会通过自由华彩路径输出。未开启时沿用自由候选入口。</li>
<li>所有候选仍需人工复核，不自动发布。当前完整声部规则不能覆盖只占部分小节的连音，数字识别亦不能称通用OCR。</li></ul>
<p><a href="run_free_cadenza.py">通用入口代码</a> · <a href="rhythm/measured_tuplets.py">比例和上下文代码</a> · <a href="rhythm/tuplet_digits.py">数字图像代码</a></p>
<h2>反证曾失败，并据此修正</h2><p>初版擦掉第一个7后，误把下方斜体词中的字形当作7，测试失败，旧结果保留。加入文字竞争／词语检查后，同一反证通过。</p>
<table><tr><th>本轮最终实际控制</th><th>结果</th></tr><tr><td>擦掉两个7</td><td>不生成7:6重建</td></tr><tr><td>只擦掉一个7</td><td>不再用斜体文字补作数字</td></tr><tr><td>擦掉对应左手正常组连梁</td><td>不能建立正常数6，不重建比例</td></tr><tr><td>源图／heads／beam／tokens整体平移</td><td>28音和比例／时值不变</td></tr><tr><td>擦掉实际8va终止钩</td><td>第二组八度作用不再成立</td></tr></table>
<p>旧193、96、47、64个源图核准片段保持；8页普通谱在开启有量模式后均无误选自由华彩。图像beam拥有代码未变，复用了已检测beam缓存并实际重跑新build和数字识别。</p>
<p><a href="round9/evidence-controls-final/results.json">5/5最终反证</a> · <a href="round9/evidence-controls/results.json">保留的早期失败</a> · <a href="round9/checks-final/results.json">6页实际候选与回归</a> · <a href="round9/ordinary-final/results.json">普通谱页</a></p>
<h2>冻结后新作品：音高12/12，节奏失败</h2><p>德彪西《第一阿拉伯风格曲》Mutopia版首个完整小节，推理前冻结拥有代码与权重，推理后身份不变。推理只收到PDF像素；作者LilyPond源码只用于评估并与实际谱页交叉阅读。</p>
<table><tr><th>项目</th><th>结果</th></tr><tr><td>可见音高</td><td>12/12顺序一致</td></tr><tr><td>原谱三连音时值</td><td>每音1/3拍</td></tr><tr><td>当前候选</td><td>每音1/2拍，没有3:2标签；本轮未产生修复</td></tr><tr><td>未覆盖原因</td><td>小节内双手接续，各谱表仅占部分小节；不满足当前“完整声部＋规则伴奏组”门槛</td></tr></table>
<p>因此不能叫新作品识别通过。没有修改和XSD有效都不证明音乐正确。此页经过诊断后，后续属于开发失败样本，需再选真正未开发作品验证。</p>
<img src="round9/new-work/first-page-preview.png"><p class="small">完整相关新谱页；首小节的打印3和双手接续是本轮独立测试范围。</p>
<p><a href="round9/new-work/frozen-test-evaluation.json">新作品失败记录</a> · <a href="round9/new-work/frozen-before-new-work.json">推理前身份</a> · <a href="reference/arabesque1-opening12-manual-author-source.json">原图／作者评估参考</a></p>
<h2>完整目标仍需补齐</h2><p>部分小节的有量连音、双手接续与多声部时钟，真实拍号／谱号像素核验，前置和弦与伴奏全量准确性，缺谱表／替代段布局和跨页八度范围仍未完成。原Op53新完整入口14页51/51和242/242尚需重新验收，不能用旧产物代替。所有已核准片段合计428音仍只是开发片段，不是整谱准确率。</p>
<p><a href="report-round8.html">第八轮历史报告</a> · <a href="round9/evaluation-summary.json">本轮结构化结果</a></p></main></html>'''
    (ROOT/'report.html').write_text(html,encoding='utf-8');print(json.dumps({'selected_development_heads':428,'final_controls_passed':result['controls_passed'],'independent_new_work_rhythm_passed':False,'general_goal_complete':False}))

if __name__=='__main__':main()
