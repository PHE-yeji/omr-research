"""Publish completed independent-column recovery with explicit evaluation scope."""
import html,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def load(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))
v=load('round27/final-verification.json');native=load('round27/native-production/results.json');old=load('round26/native-production/results.json')
summary={'round':27,'date':'2026-11-12','general_goal_complete':False,'status':'source52 omitted head recovered and anchored mixed rhythm fixed; whole page still fails','verification':v,'first_frozen_failure':'round20/first-page-evaluation.json','previous_summary':'evaluation-summary-round26.json'}
for name in ['evaluation-summary.json','evaluation-summary-round27.json']:(ROOT/name).write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
table=[]
for a,b in zip(old['rows'],native['rows']):
    aa=a['actual_playback']['candidate'];bb=b['actual_playback']['candidate'];ww=b['written_time_no_grace_control']['candidate'];table.append('<tr>'+''.join('<td>'+html.escape(str(x))+'</td>'for x in[b['source_label'],bb['expected_timed_notes'],aa['exact_pitch_time_duration_matches'],bb['exact_pitch_time_duration_matches'],ww['exact_pitch_time_duration_matches'],'通过'if bb['timed_events_equal']else'未通过'])+'</tr>')
report='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>跨谱识别实测 · 漏音恢复与独立伴奏支点</title>
<style>body{max-width:1100px;margin:36px auto;padding:0 24px;font:17px/1.7 system-ui,sans-serif;color:#20323f}h1{font-size:30px}h2{font-size:23px;margin-top:30px}aside{background:#fff2dc;border-left:5px solid #ae6a0a;padding:16px}.pass{background:#eaf6ee;border-left:5px solid #348050;padding:16px}table{border-collapse:collapse;width:100%;font-size:15px}td,th{border:1px solid #d5dee6;padding:8px;text-align:left}th{background:#f0f4f7}img{max-width:100%;border:1px solid #d5dee6}a{color:#165b9d}code{background:#eff3f6;padding:2px 4px}.muted{color:#536372}.score{width:900px;max-width:100%}</style>
<h1>第52小节漏音补回，严格17/17；通用目标仍未完成</h1><p class="muted">2026-11-12 · 第27轮 · homr + 源图复核</p>
<aside><b>整页原始实际播放217→230/237，书写时轴231/237。</b>第52小节严格记谱17/17、去装饰音时轴16/16；原始播放15/16，另一个差异来自速度上下文对装饰音占时的影响。整页原始播放仍8/11小节完整，书写时轴9/11。当前不是新的未见盲测，不能宣称全页或任意谱无错。</aside>
<h2>从原图恢复一个实际漏音</h2><p class="pass">右手完整符梁中实际存在A♯4音头，原模型没有输出；新检查由真实音头、符干、完整符梁和独立音高标尺确认，并重新检查变音符号槽。左手F♯3、A♯3、C♯4原被分割图合成一个垂直区域，重新按原图分出三个音头后，与已有三个音符逐一对应。最终增加的是一个实际右手音，没有凭和弦规则补音。</p>
<img class="score" src="round26/measure1-source.png" alt="第52小节实际原图：右手漏音所在密集符梁，左手完整伴奏和弦及休止符">
<p>左手真实三个八分音符攻击加八分休止符独立填满2/4，建立0、1/2、1、3/2时间支点。右手密集音群实际符梁层数和64分休止符的书写值总量，在独立支点1/2至1之间推导为7:4压缩。<b>原谱没有数字7，因此输出隐藏比例数字，并明确记录“从独立时间列推导”，不冒充原谱印刷数字。</b></p>
<img class="score" src="round27/rendered/measure52.svg" alt="实际候选MusicXML渲染：补回右手A升音、左手三个和弦音，保留无比例数字的原谱外观">
<h2>装饰音、速度与原始评分</h2><p>开头小音穿过符干的短斜线，由符干两侧独立墨迹支撑，恢复为有斜杠装饰音。保留原有小音eighth类型；被斜杠遮住的符旗类型未独立重分类，所以不宣称这个字形的全部字段已从图像重新认证。华彩和装饰音仍不声明固定演奏时长。</p>
<table><tr><th>评价口径</th><th>第52小节</th><th>整页</th></tr><tr><td>原始独立导入实际播放</td><td>15/16</td><td>230/237；8/11小节有时值事件完整</td></tr><tr><td>去装饰音书写时轴对照</td><td>16/16</td><td>231/237；9/11完整</td></tr><tr><td>只在评价副本统一tempo40或120</td><td>16/16，两档均相同</td><td>231/237；9/11完整</td></tr><tr><td>严格记谱字段</td><td>17/17</td><td>178/244</td></tr></table>
<p>参考包含tempo40，当前候选缺少源速度信息；导入器按速度分配装饰音占时，所以原始播放仍有一处差异。统一速度是独立评价控制，候选没有抄参考速度，原始230/237评分完整保留。不能把控制实验的231/237冒充原始实际播放成绩。</p>
<h2>可复用实现与旧谱验证</h2><p>新增可选 <code>--source-anchor-clock</code>，需要 <code>--glyph-model</code>。局部重新分割和重测几何与前序步骤隔离；同一共同符梁上的源音和休止符全部解释、完整伴奏填满继承拍号、首尾时间列独立成立、遗漏音的音高及变音槽证据明确时，才允许恢复。当前候选已有身份/音高或声部内顺序变化时拒绝覆盖。</p>
<table><tr><th>验证范围</th><th>实际结果</th></tr><tr><td>18项源图反证及保持检查</td><td>原型与生产均18/18</td></tr><tr><td>33页实际源图新原型推理</td><td>无候选或异常，旧输出逐字节保持</td></tr><tr><td>33页生产实际源图推理，分3组执行</td><td>无候选或异常，输出逐字节保持、XSD通过</td></tr><tr><td>5页完整入口：Op.53第4/7页、Op.45、旧夜曲及Op.27</td><td>保持第26轮，前轮两处跨谱音高修正保留</td></tr><tr><td>本页完整入口关闭/开启</td><td>关闭保持第26轮；开启逐字节等于已核准原型</td></tr></table>
<p>擦实际漏音头、任一和弦成员、左右手主符梁、真实休止符、独立符旗或附点，或在漏音前插入符号墨迹，都会撤回本节修正。完整图像及全部几何平移、计划重放、已有正确候选和已有音高修正保留通过。擦斜杠两侧墨迹后不再宣称存在斜杠。33页保持不等于33页全部逐音正确；这些谱已用于开发。</p>
<h2>整页结果与剩余</h2><table><tr><th>原谱小节</th><th>参考有时值音</th><th>上一轮实际匹配</th><th>当前实际匹配</th><th>书写时轴匹配</th><th>实际事件全对</th></tr>'''+''.join(table)+'''</table>
<p>输出244音＝237有时值音＋7装饰音，参考也是244；数量齐只证明计数一致，不能证明四个八度、琶音和所有表达正确。其它10小节精确事件及独立导入结果保持；原有调号/拍号/谱号/速度上下文及非连音标记保持，首次冻结失败SHA仍不变。</p>
<aside>主要残留：第59小节四个八度归属歧义；第60小节实际琶音波浪线尚未写回；源速度、全谱延音线/表情和跨页八度仍未认证。后续仍需这些源图修复，以及新的冻结未见谱测试。不能据本轮判定通用无错。</aside>
<p>真实SVG已经浏览器截图目视检查。初次截取helper给第一页插入空attributes，触发谱表异常，失败图保留在rendered/measure52-invalid-empty-context；最终仅去掉展示副本的人工空节点，真实候选保持。full、first-no-empty、first-merged三项对照均有2个谱表。全曲旧slur警告仍保留，不把渲染通过当作连线认证。</p>
<h2>文件与复跑</h2><p><a href="round27/entrypoints/new-page-on/page-04/source.candidate.musicxml">当前MusicXML</a> · <a href="round27/final-verification.json">最终验证与SHA</a> · <a href="round27/REPRODUCE.md">复跑说明</a> · <a href="round27/common-tempo-evaluation/results.json">统一速度的独立评价控制</a> · <a href="round27/production-source-results.json">生产33页回归</a> · <a href="report-round26.html">上一轮结果</a> · <a href="round20/first-page-evaluation.json">首次冻结失败</a></p><p class="muted">源谱 Noctave / The Fryderyk Chopin Institute / chopinscores，CC BY4.0；<a href="round20/new-work/source.json">来源记录</a>。上游Verovio PR4542的独立实测仍保留在round23，不计入本轮图像识别提高。</p></html>'''
report=report.replace('第60小节实际琶音波浪线尚未写回','第60小节琶音仅标在一个和弦成员上，其余两个成员尚未补全')
report=report.replace('<h2>文件与复跑</h2>','<p>另一个隔离原型已从真实波浪线和三个共享符干的音头识别到这处琶音，并为另外两个和弦成员补齐arpeggiate，不写任何数字延迟。原型独立导入第60小节28/28，整页原始播放232/237、书写对照233/237。跨谱33页中31页保持，Op.53第7、13页各另有一处相同的和弦成员漏标；两处已目视原图核准，所有音高/起音/时值及其它XML字段保持。但尚未完整入口验证，未纳入当前正式成绩，当前文件仍为230/237。</p><h2>文件与复跑</h2>')
for name in ['report.html','report-round27.html']:(ROOT/name).write_text(report,encoding='utf-8')
targets=re.findall(r'(?:href|src)="([^"]+)"',report);missing=[p for p in targets if not p.startswith(('http','#'))and not(ROOT/p).exists()];assert not missing,missing
readme=ROOT/'README.md';old=readme.read_text(encoding='utf-8')
if not old.startswith('## 当前检查点：第27轮'):
    header='''## 当前检查点：第27轮（2026-11-12）

目标active未完成。printed52严格17/17、writtennograce16/16，原始actual15/16因候选缺source tempo而grace占时不同；整页230/237 actual8/11、231/237written9/11、严格178/244，244输出=237timed+7grace。评价副本统一tempo40或120则source52实际16/16、整页231/2379/11；没有写ref tempo入candidate，不覆盖原始actual成绩。

新 `--source-anchor-clock`需glyph-model。局部chordlobes+freshbeams，从完整LH sourceattacks/rest建立两独立时间列，混合梁层+rest推7:4不称printed7；恢复实际漏A#4，LH三个chordhead映射原有3音；真实graceslash恢复，小音原eighth值保留未独立重分类。其它10measure精确事件/native和现有表达保持。18/18原型及生产反证，33页原型+另33页生产实际sourceinference均无proposal/error且byteidentical，5页完整入口保持26。本页OFF保持26/ON匹配原型。70项冻结和code在round27。

当前 [报告](report.html)、[MusicXML](round27/entrypoints/new-page-on/page-04/source.candidate.musicxml)、[最终验证](round27/final-verification.json)、[复跑](round27/REPRODUCE.md)、[交接](round27/HANDOFF.md)。首次round20失败SHA与全部旧结果保持，不称新的未见盲测；全数244不代表全音无错。第59四octave歧义、60琶音表达、source tempo及全表达和新frozenunseen继续待做，不能markcomplete。当前渲染helper第一页人工空attrs失败保留，最终去掉展示副本人工空节点，真实candidate未改。

以下保留历史，以本段为当前。

---

'''
    readme.write_text(header+old,encoding='utf-8')
print(json.dumps({'round':27,'actual':230,'expected':237,'written_control':231,'strict':[178,244],'all_local_report_targets_exist':True,'whole_page_pass':False}))
