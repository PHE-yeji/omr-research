"""Publish verified cross-score reuse without claiming whole-score correctness."""
import html,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def load(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))
v=load('round24/final-verification.json');native=load('round24/native-production/results.json');prev=load('round23/native-production/results.json')
for source,target in [('report.html','report-round23.html'),('evaluation-summary.json','evaluation-summary-round23.json')]:
    if not(ROOT/target).exists():shutil.copy2(ROOT/source,ROOT/target)
summary={'round':24,'date':'2026-11-12','general_goal_complete':False,'status':'source-ledger and empty accidental checks integrated; two other-score corrections verified; whole-page still fails','verification':v,'first_frozen_failure':'round20/first-page-evaluation.json','previous_summary':'evaluation-summary-round23.json'}
for name in ['evaluation-summary.json','evaluation-summary-round24.json']:(ROOT/name).write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
rows=[]
for a,b in zip(prev['rows'],native['rows']):
    aa=a['actual_playback']['candidate'];bb=b['actual_playback']['candidate'];rows.append('<tr>'+''.join('<td>'+html.escape(str(x))+'</td>'for x in[b['source_label'],bb['expected_timed_notes'],aa['exact_pitch_time_duration_matches'],bb['exact_pitch_time_duration_matches'],'通过'if bb['timed_events_equal']else'未通过'])+'</tr>')
report='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>跨谱复用实测 · 第24轮</title>
<style>body{max-width:1050px;margin:36px auto;padding:0 24px;font:17px/1.7 system-ui,sans-serif;color:#20323f}h1{font-size:30px}h2{font-size:23px;margin-top:30px}aside{background:#fff2dc;border-left:5px solid #ae6a0a;padding:16px}.pass{background:#eaf6ee;border-left:5px solid #348050;padding:16px}table{border-collapse:collapse;width:100%;font-size:15px}td,th{border:1px solid #d5dee6;padding:8px;text-align:left}th{background:#f0f4f7}img{max-width:100%;border:1px solid #d5dee6}a{color:#165b9d}code{background:#eff3f6;padding:2px 4px}.muted{color:#536372}</style>
<h1>可复用修正已在另外两份谱生效；通用无错尚未实现</h1><p class="muted">2026-11-12 · 第24轮 · homr + 源图复核</p>
<aside>当前开发页 Op.15 No.2 末页：有时值音的音高、起音、时值同时匹配 <b>204/237</b>，6/11小节的有时值事件完全一致。去装饰音书写时轴对照205/237。首次冻结未见测试失败仍保留；本轮是失败后的开发结果。</aside>
<h2>另外的谱：真实修改与保持</h2><p class="pass">33页旧谱运行新生产音高检查：31页音乐事件保持；另外两页各修正一个音。旧夜曲高加线音 C6→E♭6，Op.27 的 F♭3→F3。两音已对原图音头、调号/符号槽和独立导入后的音高、起音、时值核验。</p>
<table><tr><th>测试</th><th>结果</th><th>证明范围</th></tr><tr><td>33页源图及几何重放</td><td>31页保持，2处已核准修正；全部时轴/结构保持，XSD通过</td><td>新音高检查的保持性与两音正确性</td></tr><tr><td>两份其他谱完整入口，关闭/开启开关</td><td>各仅1音变化，起音/时值/结构保持</td><td>修正已实际接入，非只跑原型</td></tr><tr><td>原 Op.53 第4/7页与 Op.45 完整入口</td><td>逐字节相同</td><td>相关旧输出保持；不代表全谱无错</td></tr></table>
<p>这些旧谱已经参与开发，不能作为新未见盲测。33页没有全部逐音认证；以往51/51抽查及四段华彩242/242的通过范围也仍限于已核验内容。</p>
<h2>本轮的源图证据</h2><p>近距离低加线音可由一根实际加线与重新读取的五根长谱线共同建立音高标尺。分类取样依照实际音头和标尺定位，保持原置信阈值。第61小节三个 C♯4→A♯3，27/27有时值事件通过。</p>
<img src="round24/low-heads.png" alt="第61小节实际低加线音源图">
<p>对误加的非调号变音符号，只有实际谱内符号槽为空、前一音空间足够且不存在未解决的同小节变音延续时，才允许回到调号音。第54小节 F𝄪4→F♯4，28/28通过。应用时再次检查当前候选中前序变音状态，避免覆盖更早的源图修正。</p>
<p>新增可选 <code>--source-beam-pitches</code>，需要 <code>--glyph-model</code>。本页4处实际修正，3处已由前序时轴步骤修正的候选不重复应用。识别不读取出版方参考。自由华彩仍不宣称固定演奏时长，已印出的有量连音保持其比例。</p>
<h2>整页核对</h2><table><tr><th>原谱小节</th><th>参考有时值音</th><th>上一轮匹配</th><th>当前匹配</th><th>有时值事件全对</th></tr>'''+''.join(rows)+'''</table>
<p>参考244音＝237有时值音＋7装饰音；输出243音＝235有时值音＋8装饰音。严格记谱字段148/244，与实际播放204/237口径不同。音高修正保持全部起音、时值、声部及数量。第57小节34/34、第58小节23/23保持；第59小节时轴35/35、加入音高31/35，四个八度音仍未强改。</p>
<h2>反证与未解决内容</h2><p>当前生产图像反证20/20、空变音符号槽反证9/9、完整平移/计划重放、当前候选前序变音保留通过。前轮时轴反证14/14、5项保持检查通过。首次重跑旧高加线测试仍选候选列表首项，新增空符号槽候选使其选错对象；失败记录保留在 prior-clock-invariance，改为明确选择至少两根加线的候选后复核在 prior-clock-invariance-final，不修改生产阈值。</p>
<aside>整页仍未通过；其余小节的漏音/声部分配/时值、四个八度歧义音以及全曲连线与表情尚未全部解决。第55小节疑似独立持音正在诊断，尚未接入或计分。后续仍需冻结新未见谱验证。</aside>
<p>前轮 <a href="round23/upstream/patch-results.json">Verovio PR4542实际构建与渲染核对</a> 保留。它修复显示八度，不计作识别提升；本轮未改现有导入器。</p>
<h2>本地文件</h2><p><a href="round24/runner-page04/page-04/source.candidate.musicxml">当前MusicXML</a> · <a href="round24/final-verification.json">最终验证</a> · <a href="round24/production-reuse-verification.json">跨谱完整入口核验</a> · <a href="round24/REPRODUCE.md">复跑说明</a> · <a href="round20/first-page-evaluation.json">首次冻结失败</a></p><p class="muted">Op.15 No.2来源：Noctave / The Fryderyk Chopin Institute / chopinscores，CC BY4.0；<a href="round20/new-work/source.json">来源与获取记录</a>。</p></html>'''
for name in ['report.html','report-round24.html']:(ROOT/name).write_text(report,encoding='utf-8')
code=ROOT/'round24/code';code.mkdir(exist_ok=True)
for p in [ROOT/'run_free_cadenza.py']+sorted((ROOT/'rhythm').glob('*.py'))+sorted((ROOT/'scripts').glob('*.py')):
    target=code/p.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target)
readme=ROOT/'README.md';old=readme.read_text(encoding='utf-8')
if not old.startswith('## 当前检查点：第24轮'):
    header='''## 当前检查点：第24轮（2026-11-12）

目标active未完成。实际完整入口204/237，去装饰音书写时轴205/237，6/11有时值小节完整；严格字段仍148/244。本页新增4处源图音高修正，所有时值/起音/声部/音数保持。第54小节28/28、第61小节27/27；第57的34/34、第58的23/23保持。第59时轴35/35、音高与时轴31/35，四八度歧义未强改。

新增 `--source-beam-pitches`，需glyph-model；生产文件65项冻结在round24，完整源码快照round24/code。识别不读reference，不按曲名小节特判，华彩不宣称固定演奏时长。

跨谱33页生产运行：31页保持，夜曲C6→Eb6、Op27 Fflat3→F3各1处源图/独立导入核准修正；全部时轴结构保持、XSD通过。原Op53p4/p7和Op45完整入口byteidentical；另外两份谱完整入口ON/OFF也实际跑过且只各变化上述1音。不是33页全音正确或新的未见盲测。

20/20像素反证、9/9空槽反证、2/2平移重放、前序candidate变音状态保护通过。当前依赖重跑旧clock14/14和5/5通过；初版旧高加线测试选首候选误中无加线新候选，失败记录保留，明确选择高加线对象后复核，不改生产阈值。

当前 [报告](report.html)、[MusicXML](round24/runner-page04/page-04/source.candidate.musicxml)、[最终验证](round24/final-verification.json)、[复跑](round24/REPRODUCE.md)、[交接](round24/HANDOFF.md)。首次round20冻结失败和所有旧结果保留。前轮PR4542渲染验证保留，不混入识别分数。

仍需第52/55/56等残留、四八度歧义、全曲表达及真正未见测试。第55疑似独立quarter仅诊断未修。后续不得以旧保持代替通用完成。

以下保留历史，以本段为当前。

---

'''
    readme.write_text(header+old,encoding='utf-8')
print(json.dumps({'round':24,'production_candidate_verified':True,'cross_score_corrections':2,'whole_page_pass':False}))
