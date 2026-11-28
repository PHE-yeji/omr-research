import html,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];load=lambda p:json.loads((ROOT/p).read_text(encoding='utf-8'));v=load('round30/final-verification.json');ev=load('round30/development-evaluation.json');first=load('round29/unseen-op55no2/first-page-evaluation.json')['comparisons'][1];assert v['development']['strict']==[122,202]
summary={'round':30,'date':'2026-11-12','general_goal_complete':False,'status':'source numbered clock integrated; Op55 development122/202, sealed first failure102/202 unchanged','verification':v,'previous_summary':'evaluation-summary-round29.json','latest_first_frozen_failure':'round29/unseen-op55no2/first-page-evaluation.json','current_post_reference_development':'round30/development-evaluation.json'}
for name in ['evaluation-summary.json','evaluation-summary-round30.json']:(ROOT/name).write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
rows=[]
for a,b in zip(first['rows'],ev['rows']):rows.append('<tr>'+''.join('<td>'+html.escape(str(x))+'</td>'for x in [b['source_label'],b['expected'],b['observed'],a['strict_matches'],b['strict_matches'],b['native_matches'],'通过'if b['complete']else'未通过'])+'</tr>')
report='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>跨谱实测：印刷连音与独立伴奏时序</title><style>body{max-width:1100px;margin:36px auto;padding:0 24px;font:17px/1.7 system-ui,sans-serif;color:#20323f}h1{font-size:30px}h2{font-size:23px;margin-top:30px}aside{background:#fff2dc;border-left:5px solid #ae6a0a;padding:16px}.pass{background:#eaf6ee;padding:16px}table{border-collapse:collapse;width:100%;font-size:15px}td,th{border:1px solid #d5dee6;padding:8px;text-align:left}th{background:#f0f4f7}img{max-width:100%;border:1px solid #d5dee6}a{color:#165b9d}.muted{color:#536372}</style>
<h1>印刷四连音时序修复通过；全页仍未通过</h1><p class="muted">2026-11-12 · 第30轮 · homr + 源图证据</p>
<aside><b>通用无错目标未完成。</b>最新真正冻结新谱Op.55 No.2的首次成绩仍是102/202、5/10小节。看过失败后的本轮开发提高到122/202、6/10小节；不能将其称为新的盲测成功。参考202音、输出201音，仍有缺音和大量时序问题。</aside>
<h2>本轮修正了什么</h2><p class="pass">第58小节音符本来都找到了，但左手普通八分音符误成3:2，右手两组印刷四连音未获得实际占拍。现在连续符梁、每个实际符干及左手完整伴奏证明音值和起音；两组印刷4按独立源图时间区间确定为4:6。第58小节严格字段及独立导入均23/23，增加20个精确匹配；其余9小节音符事件保持。</p>
<img src="round30/source58.png" alt="第58小节实际源图：两组4和完整左手伴奏">
<p>一个左手符梁末端被局部取样误读为四分音符。只对完整连续符梁的实际最后接触点，且符干位置与整组物理证据一致时，才允许更正该末端；独立读到更多梁层等冲突会撤回。修正不使用参考节奏、预设复拍子比值、曲名或特定小节号。</p>
<table><tr><th>原谱小节</th><th>参考</th><th>输出</th><th>首次严格</th><th>开发严格</th><th>开发独立</th><th>有时值事件全对</th></tr>'''+''.join(rows)+'''</table>
<h2>可复用规则与保护范围</h2><p>新增可选 --source-numbered-clock。适用范围是每谱表一个单音声部、无休止/装饰音/和弦的完整小节；另一个谱表必须提供完整源图伴奏。印刷数字建立实际组数，跨谱表对齐起音和完整小节端点建立时间区间，没有内部同时起音的多节奏组不伪造内部对齐。当前候选身份、上下文或独立音值冲突时撤回整小节。</p>
<p>当前音高、变音记号、声部、连线和非连音音符表达保持；只修正源图证明的时序、连音、符梁和符干。八度线跟随同一物理音符边界，不保留过时的模型时刻。已有正确时序的候选与重复应用均逐字节保持。清晰但漏识别的新增源音会阻止修正；无法证明的分割碎片只记录，不能据此宣布源图音符库存完整。</p>
<table><tr><th>检查</th><th>结果与边界</th></tr><tr><td>生产反证</td><td>12/12：擦除任一实际4、符梁、音头、四分音符符干；空白图、增加真实未识别音、已有音高/时值/上下文冲突均保护；原样重放通过</td></tr><tr><td>33页源图实际推理与生产回放</td><td>生产计划函数AST与冻结推理一致；33/33最终输出保持。Arabesque已有正确3:2，跳过重写。保持不是33页全音认证</td></tr><tr><td>5次完整生产入口</td><td>Op.55关闭重现首次失败，开启等于核验候选；Op.62、旧Op.15及Op.53华彩测试页保持已有结果</td></tr><tr><td>不可覆盖的首次失败</td><td>Op.55首次102/202、Op.62首次143/155均保持原SHA；原Op.53的51项与242个华彩音检查不等于全曲无错</td></tr><tr><td>源码冻结</td><td>75项及完整代码快照在round30，先前记录与失败中间文件均保留</td></tr></table>
<h2>真实渲染与仍未解决的问题</h2><img src="round30/rendered/after.png" alt="实际当前候选渲染；首小节恢复两组四连音和左手真实符梁，下方其余未修小节仍可见错误连音">
<p>第58小节源图符梁与数字4已恢复，23/23书写/实响八度通过。完整页八度排版审计修正前后均200/201，第63小节原有一处问题保持。截页输出仍沿用模型推断6/4拍号，尚未从整份PDF继承源拍号。严格字段23/23不包含全表情、拍号上下文和所有版面，因此不能称整小节所有记谱已认证。</p>
<aside>下一步是第59–61小节：五连音与独立持音声部重叠、部分缺音/多音。新分支刻意没有把这些多声部误当单声部改写。第63小节音高/排版、整份PDF拍号上下文、全表达和更多真正未见谱验证也仍需处理。自由华彩继续保留自由记谱，不声明固定演奏时长。</aside>
<h2>文件与复跑</h2><p><a href="round30/entrypoints/op55-on/page-05/source.candidate.musicxml">当前开发MusicXML</a> · <a href="round30/final-verification.json">最终验证</a> · <a href="round30/development-evaluation.json">逐小节评价</a> · <a href="round30/regression-verification.json">33页回归</a> · <a href="round30/REPRODUCE.md">复跑说明</a> · <a href="round30/HANDOFF.md">交接</a> · <a href="round29/unseen-op55no2/first-page-evaluation.json">首次冻结失败</a> · <a href="report-round29.html">上一轮</a></p><p class="muted">Noctave / NIFC / chopinscores，CC BY4.0；<a href="round29/unseen-op55no2/source.json">源谱与许可</a>。Op.62开发155/155、旧Op.15开发232/237实际与233/237书写时轴保持，四处八度歧义不强改。</p></html>'''
targets=re.findall(r'(?:href|src)="([^"]+)"',report);assert all((ROOT/p).exists()for p in targets if not p.startswith(('http','#')))
for name in ['report.html','report-round30.html']:(ROOT/name).write_text(report,encoding='utf-8')
readme=ROOT/'README.md';old=readme.read_text(encoding='utf-8');header='''## 当前检查点：第30轮（2026-11-12）

目标未完成。Op.55开发122/202、6/10小节；首次冻结仍102/202、5/10且SHA保持。第58小节23/23严格及独立时序，印刷两组4经源图独立伴奏列证明4:6，左手误3:2移除。其余9小节事件保持、音高/变音/非连音表达保持，恢复实际符梁与符干；八度方向跟随物理音符边界。不是新盲测成功，输出201 vs参考202。

新增可选 `--source-numbered-clock`：每谱表一个单音声部、无休止/装饰/和弦、完整源图伴奏，数字与边界共同证实比值。生产12/12反证、逐字节幂等，33页实际源图计划推理且生产AST相同、输出回放33/33保持。5次完整入口新谱OFF/ON及Op.62/Op.15/Op.53p4保持通过。75文件冻结与源码快照。拍号仍模型6/4未继承全文上下文；全页排版八度200/201，源63原问题保持，不称全记谱认证。

当前 [报告](report.html)、[验证](round30/final-verification.json)、[开发MusicXML](round30/entrypoints/op55-on/page-05/source.candidate.musicxml)、[评价](round30/development-evaluation.json)、[复跑](round30/REPRODUCE.md)、[交接](round30/HANDOFF.md)。Op.62开发155/155与原失败143/155、旧Op.15的232/237及4八度歧义均保持。下一步Op.55源59–61五连音和独立持音多声部/缺多音、63音高/布局、全文拍号及更多未见验证。自由华彩无固定演奏时长声明。

以下保留历史，以本段为当前。

---

'''
if not old.startswith('## 当前检查点：第30轮'):readme.write_text(header+old,encoding='utf-8')
print(json.dumps({'round':30,'local_report_targets_exist':True,'development':[122,202],'first_frozen_still':[102,202],'general_goal_complete':False}))
