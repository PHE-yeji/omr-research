"""Publish final polyphonic-clock evidence while preserving failed unseen test."""
import html,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def load(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))
v=load('round26/final-verification.json');native=load('round26/native-production/results.json');old=load('round25/native-production/results.json')
summary={'round':26,'date':'2026-11-12','general_goal_complete':False,'status':'source polyphonic clock/rests/printed triplets fixed in bar56; whole page still fails','verification':v,'first_frozen_failure':'round20/first-page-evaluation.json','previous_summary':'evaluation-summary-round25.json'}
for name in ['evaluation-summary.json','evaluation-summary-round26.json']:(ROOT/name).write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
table=[]
for a,b in zip(old['rows'],native['rows']):
    aa=a['actual_playback']['candidate'];bb=b['actual_playback']['candidate'];table.append('<tr>'+''.join('<td>'+html.escape(str(x))+'</td>'for x in[b['source_label'],bb['expected_timed_notes'],aa['exact_pitch_time_duration_matches'],bb['exact_pitch_time_duration_matches'],'通过'if bb['timed_events_equal']else'未通过'])+'</tr>')
report='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>跨谱识别实测 · 复调与真实休止符</title>
<style>body{max-width:1050px;margin:36px auto;padding:0 24px;font:17px/1.7 system-ui,sans-serif;color:#20323f}h1{font-size:30px}h2{font-size:23px;margin-top:30px}aside{background:#fff2dc;border-left:5px solid #ae6a0a;padding:16px}.pass{background:#eaf6ee;border-left:5px solid #348050;padding:16px}table{border-collapse:collapse;width:100%;font-size:15px}td,th{border:1px solid #d5dee6;padding:8px;text-align:left}th{background:#f0f4f7}img{max-width:100%;border:1px solid #d5dee6}a{color:#165b9d}code{background:#eff3f6;padding:2px 4px}.muted{color:#536372}.score{width:900px;max-width:100%}</style>
<h1>第56小节复调节奏修复：22/22；整页217/237</h1><p class="muted">2026-11-12 · 第26轮 · homr + 源图复核</p>
<aside><b>可复用规则继续得到验证，通用无错仍未实现。</b>本页同时满足音高、起音、时值的有时值事件205→217/237；去装饰音的书写时轴对照218/237，8/11小节有时值事件一致。当前是失败后的开发结果，不是新的冻结未见盲测。</aside>
<h2>原图证据与实际输出</h2><p class="pass">第56小节严格音高、谱表、起音、时值、类型及连音比例22/22；独立导入18/18有时值事件全对，4个装饰音的音高顺序一致。正常字号、实际连在主符梁上的G♯4原被误标为装饰音，现恢复正常32分音符。三连音由原谱印刷3证明，四个声部全部独立填满2/4，原图同列音的起音也一致。</p>
<img class="score" src="round26/measure5-source.png" alt="第56小节原图，真实三连音、小音、独立声部及32分休止符">
<p>下图由实际候选MusicXML导入后渲染；原型与完整入口候选逐字节相同。</p><img class="score" src="round26/rendered/measure56.svg" alt="实际候选的第56小节渲染，主音和装饰小音、三连音及独立声部">
<p>保留实际32分休止符；模型额外的四分休止符只在注意位置确实空白、源图没有对应休止符且全部物理声部已经完整覆盖时才移除。小音按图像顺序归于同方向符干的主声部，仍保留自由装饰表达，不宣称固定演奏时长。</p>
<h2>同时修复的通用读取问题</h2><p>下行符干的符旗在本例和所用两套通用字体中均位于符干右侧；旧读取器向左裁图，并擦除了模板错误的一边，导致真实八分音符被拒绝。现在改为实际右侧取样并匹配正确模板边缘，保留原置信阈值。休止符分类同时加入升降还原号、音头及符旗作为竞争类别，避免把升号强行分成四分休止符。</p>
<p>新增可选 <code>--source-polyphonic-clock</code>。全部音头与符干、符梁/符旗/附点、休止符和连音数字须由源图解释；完整声部和同列时间约束均成立才替换。识别不读取参考谱，也不按曲名、小节号或目标音数特判。当前候选若已有不同音高修正或声部内身份顺序不一致，则保留原候选供后续协调。</p>
<h2>旧谱与反证</h2><table><tr><th>范围</th><th>实际结果</th></tr><tr><td>新复调模块，33页真实源图及几何</td><td>无候选或异常，全部候选逐字节保持</td></tr><tr><td>符旗修复影响的旧时轴，33页重新运行</td><td>无新增候选或异常</td></tr><tr><td>原Op.53第4/7页、Op.45、旧夜曲及Op.27完整入口</td><td>5页均保持第25轮，先前两个跨谱音高修正保留</td></tr><tr><td>本页完整入口关闭/开启新模块</td><td>关闭保持第25轮；开启为已核准的新结果</td></tr><tr><td>当前生产反证</td><td>新时轴17/17、符旗与休止符11/11；旧时轴14/14与5/5保持检查通过</td></tr></table>
<p>擦掉三连音数字、改为真实2、擦音头/小符梁/主符梁/实际符旗/休止符，或在原空休止符位置插入墨迹，都会撤回本节修正；完整平移、计划重放、已正确候选和已有音高修正保护通过。33页保持性不代表33页全音正确；这些谱已经用于开发，仍需新的未见验证。</p>
<h2>整页结果与剩余</h2><table><tr><th>原谱小节</th><th>参考有时值音</th><th>上一轮匹配</th><th>当前匹配</th><th>有时值事件全对</th></tr>'''+''.join(table)+'''</table>
<p>参考244音＝237有时值音＋7装饰音；输出243音＝236有时值音＋7装饰音。严格记谱字段165/244，与独立播放217/237口径不同。只重建第56小节，其它10小节的精确事件及独立导入结果保持，既有非连音标记没有删除。但已有漏识别的表情或跨小节连线并未因此得到认证。</p>
<aside>第52小节仍有漏音和错时；第59小节4个八度音仍有归属歧义；第60小节有琶音表达与导入播放差异。全曲延音线、表情、跨页八度及任意新谱均未全部认证。不能宣称51/51适用于所有谱，或整页已经无错。</aside>
<p>单小节渲染提示有跨小节slur结束不能在截取片段内匹配；全曲连线未认证。最初PyMuPDF渲染此SVG为空白的失败尝试保留，展示采用真实SVG及已目视查看的<a href="round26/rendered/measure56-browser.png">浏览器截图</a>。之前<a href="round23/upstream/patch-results.json">Verovio PR4542实测</a>保留，八度显示修复不计作识别提高。</p>
<h2>文件与复跑</h2><p><a href="round26/entrypoints/new-page-on/page-04/source.candidate.musicxml">当前MusicXML</a> · <a href="round26/final-verification.json">最终验证与SHA</a> · <a href="round26/REPRODUCE.md">复跑说明</a> · <a href="round26/production-controls/results.json">源图反证</a> · <a href="report-round25.html">上一轮结果</a> · <a href="round20/first-page-evaluation.json">首次冻结失败</a></p><p class="muted">源谱 Noctave / The Fryderyk Chopin Institute / chopinscores，CC BY4.0；<a href="round20/new-work/source.json">来源记录</a>。</p></html>'''
for name in ['report.html','report-round26.html']:(ROOT/name).write_text(report,encoding='utf-8')
targets=re.findall(r'(?:href|src)="([^"]+)"',report);missing=[p for p in targets if not p.startswith(('http','#'))and not(ROOT/p).exists()];assert not missing,missing
readme=ROOT/'README.md';old=readme.read_text(encoding='utf-8')
if not old.startswith('## 当前检查点：第26轮'):
    head='''## 当前检查点：第26轮（2026-11-12）

目标active未完成。第56小节严格22/22、独立18/18timed及4grace顺序全对，整页217/237 actual、218/237 writtenno-grace、8/11完整timedbars、严格165/244。输出243=236timed+7grace；原244=237+7，其余10小节精确事件/独立native保持，仍不是整页通过。

新 `--source-polyphonic-clock`：源图值/真实rests/printed3+每个物理声部完整meter+同列起音一致，修正常字号被误grace及tuplets/多声部时轴。修改source_flag_values下行符干改右侧取样，原阈值不变；新增source_rest_values与source_polyphonic_clock。当前production17/17+symbol11/11、旧clock14/14+5/5；新33页无proposal且byteidentical，受符旗修复影响的旧clock33页也无proposal/error。完整入口新页OFF保持25/ON匹配原型，Op53p4/p7、Op45、另外nocturne/op27五页byteidentical，旧两处跨谱修正保留。68项冻结及源码快照在round26。

当前 [报告](report.html)、[MusicXML](round26/entrypoints/new-page-on/page-04/source.candidate.musicxml)、[最终验证](round26/final-verification.json)、[复跑](round26/REPRODUCE.md)、[交接](round26/HANDOFF.md)。真实SVG和browserPNG已目视检查，初PyMuPDF空白PNG失败保留不用。当前是post-reference开发，不称新盲测，首次round20失败和全部旧结果保留。自由华彩不宣称固定演奏时长。printed52/59/60、全表达与新frozenunseen仍需继续，不能markcomplete。

以下保留历史，以本段为当前。

---

'''
    readme.write_text(head+old,encoding='utf-8')
print(json.dumps({'round':26,'actual':217,'expected':237,'complete_timed_bars':8,'all_report_local_targets_exist':True,'whole_page_pass':False}))
