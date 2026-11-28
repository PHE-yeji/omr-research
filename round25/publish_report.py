"""Publish completed source-stem-role integration with limited reuse claims."""
import html,json,re,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def load(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))
v=load('round25/final-verification.json');native=load('round25/native-production/results.json');prior=load('round24/native-production/results.json')
assert v['whole_page_actual']['exact_matches']==205
summary={'round':25,'date':'2026-11-12','general_goal_complete':False,'status':'independent held-stem role integrated; other-score corrections preserved; whole page still fails','verification':v,'first_frozen_failure':'round20/first-page-evaluation.json','previous_summary':'evaluation-summary-round24.json'}
for name in ['evaluation-summary.json','evaluation-summary-round25.json']:(ROOT/name).write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
table=[]
for a,b in zip(prior['rows'],native['rows']):
    aa=a['actual_playback']['candidate'];bb=b['actual_playback']['candidate'];table.append('<tr>'+''.join('<td>'+html.escape(str(x))+'</td>'for x in[b['source_label'],bb['expected_timed_notes'],aa['exact_pitch_time_duration_matches'],bb['exact_pitch_time_duration_matches'],'通过'if bb['timed_events_equal']else'未通过'])+'</tr>')
report='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>跨谱识别实测 · 独立持音声部</title>
<style>body{max-width:1050px;margin:36px auto;padding:0 24px;font:17px/1.7 system-ui,sans-serif;color:#20323f}h1{font-size:30px}h2{font-size:23px;margin-top:30px}aside{background:#fff2dc;border-left:5px solid #ae6a0a;padding:16px}.pass{background:#eaf6ee;border-left:5px solid #348050;padding:16px}table{border-collapse:collapse;width:100%;font-size:15px}td,th{border:1px solid #d5dee6;padding:8px;text-align:left}th{background:#f0f4f7}img{max-width:100%;border:1px solid #d5dee6}a{color:#165b9d}code{background:#eff3f6;padding:2px 4px}.muted{color:#536372}</style>
<h1>独立持音声部修正；整页205/237，7/11小节一致</h1><p class="muted">2026-11-12 · 第25轮 · homr + 源图复核</p>
<aside><b>方案有已验证的复用能力，通用无错尚未实现。</b>Op.15 No.2末页同时满足音高、起音、时值的有时值音205/237；去装饰音书写时轴对照206/237。7/11小节有时值事件完全一致。首次冻结未见测试失败永久保留；本轮仍是看过失败后的开发，不能称新盲测成功。</aside>
<h2>本轮修正为何不是按答案补时值</h2><p class="pass">第55小节 F♯3 的上行裸符干是真实独立四分音符。旧取样把它左上方另一个音符的椭圆音头当作一条符梁，误读为八分音符。新检查要求实际双符干、可见间隙以及伴随下行声部的完整真实符梁，再排除已证明分离的椭圆区域，由原有四分音符、符旗及附点检查确认。</p>
<img src="round24/held-note-detail.png" alt="实际源图放大：上方音符下行符干与下方四分音符上行裸符干独立">
<p>F♯3起音保持1/2拍、时值1/2→1拍，分配独立声部，避免与同一旧声部后续音重叠。规范序列化后，只有这一个音的时值/类型/声部改变；所有其他音符字段、方向标记、调号、拍号、谱号和小节线保持。独立导入确认第55小节15/15有时值事件一致，两个装饰音顺序也保持。</p>
<p>新增可选 <code>--source-stem-roles</code>。实际音高仍由既有源图检查处理，本步骤不补音名。自由华彩继续不宣称固定演奏时长，已印连音比例保留。识别不读取出版方参考。</p>
<h2>其他谱的真实复用结果</h2><table><tr><th>验证范围</th><th>结果</th></tr><tr><td>前轮33页源图音高检查</td><td>31页保持；旧夜曲C6→E♭6、Op.27 F♭3→F3各1处经原图及独立导入核准，时轴结构保持</td></tr><tr><td>本轮33页独立持音检查</td><td>没有候选或异常；输出逐字节不变</td></tr><tr><td>原Op.53第4/7页、Op.45、旧夜曲、Op.27完整入口</td><td>5页全部逐字节保持第24轮结果，前轮两处跨谱修正保留</td></tr><tr><td>本页完整入口关闭/开启新检查</td><td>关闭等于第24轮；开启只有已核准的1处持音修正</td></tr></table>
<p>上述旧谱已参与开发；保持性与少数音的核准不等于33页全部逐音无错。原51/51抽查和四段242音的结果保持其原有范围，没有扩展成全谱认证。</p>
<h2>整页结果</h2><table><tr><th>原谱小节</th><th>参考有时值音</th><th>上一轮匹配</th><th>当前匹配</th><th>有时值事件全对</th></tr>'''+''.join(table)+'''</table>
<p>参考244音＝237有时值音＋7装饰音；输出243音＝235有时值音＋8装饰音。严格记谱字段149/244，与独立实际播放205/237口径不同。第54小节28/28、第57小节34/34、第58小节23/23、第61小节27/27保持。第59小节时轴35/35、加入音高31/35，四个八度歧义音未强改。</p>
<h2>反证与边界</h2><p>新生产检查15/15通过：真实音头/符干/伴随符梁擦除会撤回；新增真实符梁、连接到邻音符干、附点会拒绝；完整图像与全部几何平移、计划序列化重放、已正确候选及现有延音状态保护通过。新模块和入口在完整运行时冻结哈希，所有输出XSD通过。</p>
<aside>仍有其它小节的漏音、错时与装饰音差异，四个八度歧义，以及全曲连线/表情尚未认证。该方案不能保证其他任意谱51/51或节奏全对。后续需解决残留并再次冻结新未见谱验证。</aside>
<p>前轮 <a href="round23/upstream/patch-results.json">Verovio PR4542本地构建实测</a>继续保留；它的八度显示修复不计入识别提高。本轮没有更换独立导入器。</p>
<h2>文件与复跑</h2><p><a href="round25/entrypoints/new-page-on/page-04/source.candidate.musicxml">当前MusicXML</a> · <a href="round25/final-verification.json">最终验证与SHA</a> · <a href="round25/REPRODUCE.md">复跑说明</a> · <a href="round25/production-role-controls/results.json">15项检查</a> · <a href="report-round24.html">前轮跨谱核对详情</a> · <a href="round20/first-page-evaluation.json">首次冻结失败</a></p><p class="muted">源谱：Noctave / The Fryderyk Chopin Institute / chopinscores，CC BY4.0；<a href="round20/new-work/source.json">来源记录</a>。</p></html>'''
for name in ['report.html','report-round25.html']:(ROOT/name).write_text(report,encoding='utf-8')
targets=re.findall(r'(?:href|src)="([^"]+)"',report);missing=[p for p in targets if not p.startswith(('http','#'))and not(ROOT/p).exists()];assert not missing,missing
readme=ROOT/'README.md';old=readme.read_text(encoding='utf-8')
if not old.startswith('## 当前检查点：第25轮'):
    header='''## 当前检查点：第25轮（2026-11-12）

目标active未完成。独立持音声部修正已完整入口验证：205/237 actual，去装饰音书写时轴206/237，7/11timedbars完整，严格字段149/244。第55小节15/15，其余10小节独立导入全保持。只有F#3 onset1/2 duration1/2→1及独立voice变化；所有其他音符字段和非音符标记保持。

新增可选 `--source-stem-roles`，识别不读reference、不按曲名小节特判。源图裸upstem+独立neighbor downstem+真实rails+visiblegap证明，排除误作beam的独立椭圆再用原quarterreader。15/15控制；33页新生产pass没有proposal，byteidentical。Op53p4/p7、Op45、另外nocturne/op27完整入口5页byteidentical，前轮两处跨谱音高修正保留。新页OFF等于round24，ON等于已核准原型。冻结66项及源码快照在round25。

当前 [报告](report.html)、[MusicXML](round25/entrypoints/new-page-on/page-04/source.candidate.musicxml)、[最终验证](round25/final-verification.json)、[复跑](round25/REPRODUCE.md)、[交接](round25/HANDOFF.md)。首次round20冻结失败及所有旧结果保留；本轮为post-reference开发，不称新的盲测或33页全音正确。自由华彩仍无固定演奏时长声明。第59四八度歧义、printed52/56/60残留、全谱表达及新未见测试仍需继续。

以下保留历史，以本段为当前。

---

'''
    readme.write_text(header+old,encoding='utf-8')
print(json.dumps({'report_round':25,'all_local_targets_exist':True,'actual':205,'expected_timed':237,'complete_timed_bars':7,'whole_page_pass':False}))
