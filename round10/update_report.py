"""Publish an auditable checkpoint without changing recognition code."""
import hashlib,html,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];folder=ROOT/'round10'
def read(p):return json.loads((ROOT/p).read_text())
sch=read('round10/new-work/frozen-test-evaluation.json')
handoff=read('round10/handoff12-final-verification.json')
checks=read('round10/checks-final/results.json')
controls=read('round10/handoff-controls/results.json')+read('round10/prior-evidence-controls/results.json')
ordinary=read('round10/ordinary-final/results.json')
entry=read('round10/runner-arabesque/manifest.json')['pages'][0]
assert entry['candidate_sha256']==handoff['candidate_sha256']
assert len(controls)==12 and all(x['passed']for x in controls)
assert len(ordinary)==8 and all(x['passed']for x in ordinary)
assert len(checks)==7
for name in ['report.html','evaluation-summary.json']:
    p=ROOT/name;old=ROOT/('report-round9.html'if name.endswith('html')else'evaluation-summary-round9.json')
    if not old.exists():shutil.copy2(p,old)
summary={'date':'2026-11-11','round':10,'general_goal_complete':False,
 'conclusion':'Reusable on tested local mechanisms; arbitrary-score zero-error recognition is not established. Frozen Schubert new-page test has two pitch errors.',
 'new_development_result':handoff,'development_fragments':{'liebestraum_p2':193,'liebestraum_p5':96,'rhapsody_p5':47,'nocturne_op9':64,'nocturne_op27':28,'arabesque_opening':12,'selected_pitch_total':440,'whole_score_accuracy_claimed':False},
 'independent_new_work':sch,'ordinary_negative_pages':ordinary,'actual_pixel_controls':controls,
 'actual_entrypoint_matches_verified_candidate':True,'source_code_and_weights_frozen_before_new_work':77,
 'unresolved':['Schubert printed E#4 interpreted as E4 at printed bars4 and12; newly diagnosed development failure after this frozen evaluation.',
 'Source-pixel clef erasure counterfactual still fails in historical round7.',
 'Original 6/8 vs baseline3/4 meter engraving in Op27 remains wrong.',
 'Arbitrary partial tuplets, polyphony, sustained accompaniment, source layout and cross-page octave context not generally supported.',
 'Full original Op53 new-rhythm-entrypoint14-page regression remains pending; historical51/51 and242/242 are not a new-entrypoint pass.',
 'This is one independent full-page pitch/rhythm evaluation, not independent whole-score certification.'],
 'sources':{'new_pdf':'round10/new-work/schubert-op90-no2.pdf','evaluation_reference':'reference/schubert-op90-no2-page01-manual-author-source.json'},
 'reference_used_by_inference':False,'performance_seconds_for_free_cadenza':None}
(ROOT/'evaluation-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
(folder/'evaluation-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
body='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>通用 OMR 第十轮实测：可复用范围与换谱失败</title>
<style>body{font:17px/1.65 system-ui,sans-serif;background:#f4f6f8;color:#162538;max-width:1120px;margin:40px auto;padding:0 28px}h1{font-size:34px;line-height:1.3}h2{margin-top:36px}section{background:white;border:1px solid #dbe2ea;border-radius:12px;padding:24px;margin:22px 0}table{border-collapse:collapse;width:100%}td,th{border-bottom:1px solid #dbe2ea;padding:12px;text-align:left}img{max-width:100%;background:white}a{color:#145aa6}.bad{color:#b12727;font-weight:bold}.ok{color:#196c44;font-weight:bold}.small{color:#4f5e70;font-size:14px}</style>
<h1>换其他谱后，能复用到什么程度？</h1><p>第十轮 · 2026-11-11 · 印刷五线谱 PDF 实测</p>
<section><strong>结论：部分识别规则可复用，尚不能保证任意谱无错。</strong><p>冻结代码后首次测试舒伯特《即兴曲》Op.90 No.2 第1页：220个可见音中218个音高、谱表与节奏联合吻合，2个 E♯4 被识别成 E4。音符／休止共234个事件的起点、时值、书写类型与连音比例吻合；整页音乐准确性仍判失败。</p><p>新增修复层没有改动这页的音高与节奏。这里正确的部分来自原 homr 基线，不能归功于新增修复。仅识别第1页，PDF其余12页未测试。</p></section>
<section><h2>实际对照结果</h2><table><tr><th>作品／范围</th><th>结果</th><th>证据性质</th></tr>
<tr><td>舒伯特 Op.90 No.2 第1页全部可见音与休止</td><td class="bad">音高218/220；节奏234/234；整页失败</td><td>未调参的新作品冻结测试；两处错音保留</td></tr>
<tr><td>德彪西《第一阿拉伯风格曲》首小节</td><td class="ok">12/12，四组3:2，每音1/3四分音符单位，终点4</td><td>此前独立测试失败，本轮修复后属开发样本</td></tr>
<tr><td>肖邦 Op.27 No.2 两组双音七连音</td><td>28/28，14次攻击，7:6，每次3/14</td><td>开发片段回归；6/8误写3/4仍未修</td></tr>
<tr><td>肖邦 Op.9 No.2 自由华彩</td><td>64/64；前60个16分、末4个8分</td><td>开发片段回归；保留自由记谱，无固定演奏时长</td></tr>
<tr><td>李斯特《爱之梦》《匈牙利狂想曲》所选片段</td><td>193、96、47音回归保持</td><td>开发片段；伴奏与前缀并非全部核准</td></tr></table><p class="small">440是所选开发片段的音符总数，不是全谱准确率。原肖邦Op.53历史51/51与242/242产物保留，但新节奏入口的完整14页回归本轮仍未完成。</p></section>
<section><h2>新谱发现的两处实错</h2><p>印刷第4、12小节右手第二音，应为 E♯4，输出 E4。实际音头数没有少，漏掉的是升号意义。它说明“音数齐全”不能作为“不漏音且无错音”的验收替代。</p>
<img src="round10/previews/schubert-source-Esharp-bar4.png" alt="原谱第4小节，F升后第二音E升，输出却为E还原"><p class="small">原图局部：第二个升号对应E♯。评估以原图和排版者音符源码交叉核对，参考答案未传入推理。</p>
<p><a href="round10/new-work/frozen-test-evaluation.json">冻结测试逐项结果</a> · <a href="reference/schubert-op90-no2-page01-manual-author-source.json">整页234事件参考</a> · <a href="round10/schubert-independent-test/page-01/source.candidate.musicxml">保留错误的实际MusicXML</a> · <a href="round10/new-work/schubert-op90-no2.pdf">原PDF</a></p></section>
<section><h2>本轮新增的可复用规则</h2><p>对粘在谱线／连梁上的印刷数字，先从实际像素分离笔画，再用通用音乐字体与斜体数字比较；不是从音符数量猜“3”。四组数字、物理连梁、音高／谱表顺序及完整小节覆盖共同支持双手接续的统一时间线。</p><p>当前接续模式仅支持同类梁、每组都有可读数字、全部可见事件为单音且完整覆盖的小节。拍号仍来自基线；任意多声部、残余休止／持续伴奏及部分小节连音还没有通用解。</p>
<img src="round10/previews/arabesque12-1.png" alt="双手接续的12音三连音片段"><p><a href="round10/previews/arabesque12.musicxml">可编辑12音片段</a> · <a href="round10/handoff12-final-verification.json">逐音节奏核准</a></p></section>
<section><h2>验证与限制</h2><p>本轮12/12像素反证通过：分别擦除四个3、全部数字或实际一组梁时，不再恢复完整3:2；把原图与所有几何平移37/23后音乐保持。旧两组7、另一手实际梁与8va钩的5项控制也保持。普通8页未误选自由华彩／有量重建，这并不证明普通页音乐全部准确。</p><p>实际入口重新检测连梁后，Arabesque产物与核准候选字节相同。77项本地代码／权重身份在获取舒伯特谱前冻结，测试后均保持。输出格式有效不等同音乐正确。</p><p class="bad">仍未解决：新谱两处临时升号；真实谱号像素校验；Op27拍号写法；任意复调与跨页上下文；原Op53新入口14页完整回归；独立整谱验收。</p>
<p><a href="round10/handoff-controls/results.json">新7项反证</a> · <a href="round10/prior-evidence-controls/results.json">旧5项反证</a> · <a href="round10/ordinary-final/results.json">8页负控制</a> · <a href="round10/checks-final/results.json">7页候选回归</a> · <a href="evaluation-summary.json">完整机器可读结果</a> · <a href="report-round9.html">历史第九轮</a></p></section>
</html>'''
(ROOT/'report.html').write_text(body,encoding='utf-8')
intro='''## 第十轮：换谱实测（2026-11-11）

当前结论：局部机制可复用，任意谱零错未实现。最新 [report.html](report.html) 与 [evaluation-summary.json](evaluation-summary.json) 已更新。

- 冻结77项代码／权重后，首次实跑舒伯特《即兴曲》Op.90 No.2第1页；原图／排版者源码评估侧核对全部220音、14休止：音高218/220，音符及休止节奏234/234；第4、12印刷小节 E♯4→E4，两处错音，整页FAIL。其余12页未测。修复层无音高／节奏改动，正确部分来自homr基线，normalize仅新增10个变音显示标签。
- Arabesque首小节此前失败已修为12/12，四组实际3、双手接续统一时钟、3:2和每音1/3拍；已用于调参，属开发样本。新增通用字体OCR粘连分离与完整小节接续规则，无页号／答案补音。
- 旧193/96/47/64/28所选开发音回归保持，加新12共440开发音；不能视为全谱准确率。8页普通负控制和12/12实际像素控制通过。历史删谱号反证FAIL仍未解决。
- 实际入口 `run_free_cadenza.py --measured-tuplets` 重跑Arabesque，与核准候选字节一致。自由华彩仍保留自由记谱，不赋固定秒数；真实连音保留实际比例。
- 本轮产物：[新谱冻结结果](round10/new-work/frozen-test-evaluation.json)、[舒伯特实际输出（含两处错音）](round10/schubert-independent-test/page-01/source.candidate.musicxml)、[Arabesque可编辑片段](round10/previews/arabesque12.musicxml)。

剩余：临时变音与谱号像素校验、Op27原6/8拍号、任意复调／部分连音与跨页状态、原Op53新入口14页51/51及242/242完整回归、独立整谱验收。通用目标保持未完成。以下是历史记录，遇冲突以本节为准。

---

'''
for name in ['README.md','ACCEPTANCE.md','NEXT.md']:
    p=ROOT/name;text=p.read_text(encoding='utf-8')
    if '## 第十轮：换谱实测'not in text[:1000]:p.write_text(intro+text,encoding='utf-8')
print(json.dumps({'report':'report.html','new_work_pitch':'218/220','new_work_rhythm':'234/234','controls':'12/12','ordinary':'8/8','entrypoint_match':True,'general_goal_complete':False}))
