"""Publish verified round29 results without concealing the new first-run failure."""
import html,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def load(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))
v=load('round29/final-verification.json')
un=load('round29/unseen-op55no2/first-page-evaluation.json')['comparisons'][1]
native=load('round29/unseen-op55no2/native-first-results.json')
assert un['strict_matches']==102 and un['source_notes']==202 and len(native['rows'])==10
summary={'round':29,'date':'2026-11-12','general_goal_complete':False,'status':'closed source octave transfer verified; new frozen Op55No2 first test failed102/202','verification':v,'previous_summary':'evaluation-summary-round28.json','new_frozen_unseen_failure':'round29/unseen-op55no2/first-page-evaluation.json','op62_first_frozen_failure':'round28/unseen-op62/first-page-evaluation.json','op62_post_reference_development':'round29/production-op62-evaluation/evaluation.json'}
for name in ['evaluation-summary.json','evaluation-summary-round29.json']:(ROOT/name).write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
rows=[]
for a,b in zip(un['rows'],native['rows']):
    n=b['actual_playback']['candidate']
    rows.append('<tr>'+''.join('<td>'+html.escape(str(x))+'</td>'for x in [a['source_label'],a['expected_notes'],a['observed_notes'],a['strict_matches'],n['exact_matches'],'通过'if n['timed_events_equal']else'未通过'])+'</tr>')
report='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>跨谱实测：八度修复与新谱失败</title><style>body{max-width:1100px;margin:36px auto;padding:0 24px;font:17px/1.7 system-ui,sans-serif;color:#20323f}h1{font-size:30px}h2{font-size:23px;margin-top:30px}aside{background:#fff2dc;border-left:5px solid #ae6a0a;padding:16px}.pass{background:#eaf6ee;padding:16px}table{border-collapse:collapse;width:100%;font-size:15px}td,th{border:1px solid #d5dee6;padding:8px;text-align:left}th{background:#f0f4f7}img{max-width:100%;border:1px solid #d5dee6}a{color:#165b9d}.muted{color:#536372}</style>
<h1>八度修复已跨谱生效；通用无错仍未实现</h1><p class="muted">2026-11-12 · 第29轮 · homr + 源图证据</p>
<aside><b>最新冻结新谱测试未通过。</b>《夜曲》Op.55 No.2最后一整页（第58–67小节）：参考202音、输出201音，严格字段与独立导入均102/202，5/10小节完全一致。另一份Op.62开发后155/155不能替代这次首次失败。</aside>
<h2>先冻结，再识别，最后取得参考</h2><p>取得本轮Op.55源PDF和参考前冻结133项代码、模型和字体文件，预选整个最后PDF页。5页PDF第5页首次识别完成、候选封存后，才取得配套MusicXML；全部冻结文件保持。事先看过出版方作品介绍，模型预训练是否接触过作品未知，因此这里只指本轮流程未见。首次候选SHA与原文件保持。</p>
<img src="round29/unseen-op55no2/last-page-preview.png" alt="Op55No2最后一整页，第58至67小节">
<table><tr><th>原谱小节</th><th>参考音数</th><th>输出音数</th><th>严格匹配</th><th>独立匹配</th><th>完整时值事件</th></tr>'''+''.join(rows)+'''</table>
<p>首次候选已经通过通用八度分支修正15音，但五连音、持音声部与各声部时间进度仍有大范围问题，第59、60小节还存在音高或音数差异。本轮未为此新失败修改识别。早期评价误取9小节，现已按源图改为完整10小节；错误范围的中间文件原样保留，当前102/202才是完整页成绩。</p>
<h2>已经验证的可复用八度修复</h2><p class="pass">Op.62 No.1原始首次冻结结果143/155、7/9小节。修复后完整入口155/155、9/9小节，12音只改八度。该结果属于看过参考后的开发验证；首次失败文件保持。33页生产源图回归中，32页输出保持，Op.53第14页另有5音得到源图核准的八度修正。</p>
<p>原子发布原先被一处误分割的符梁拐角阻断。现在只有“小于普通音头、偏离音高线、实际连续厚符梁、去除符梁后没有音头椭圆残留”等条件同时满足，才否定该碎片为音头；真实小音符不据此删除。随后按完整候选身份逐音核对，整段传递已证明的八度，存在任何身份或八度标记冲突就不改整段。不按曲名、小节号或参考音高特判。</p>
<img src="round28/unseen-octave-probe/head-95.png" alt="实际符梁拐角误分割"><img src="round29/rendered/op62.png" alt="实际修复候选渲染，八度线可见">
<table><tr><th>验证</th><th>结果和限制</th></tr><tr><td>反证与保护</td><td>16/16：擦除8、虚线、终钩、真实音头、实际符梁均拒绝；插入真实椭圆、增加未识别音头、已有音高或时值冲突均保护整段</td></tr><tr><td>完整入口</td><td>最终版本5次含变化分支；另6次无事务入口保持，AST确认随后修改仅移除未执行分支的重复归一化</td></tr><tr><td>XML保留</td><td>捕获并修复重复归一化新增还原记号的问题，保留失败记录。最终只改八度及源图八度方向节点，所有原有变音与其他表达保持</td></tr><tr><td>书写与实响八度</td><td>Op.62检查155/155；Op.53第14页488/488。后者是书写/实响一致性检查，不能称488音识别全对</td></tr><tr><td>旧Op.15开发页</td><td>保持232/237实际播放、233/237去装饰音书写时轴；原4处八度歧义不强改</td></tr></table>
<p>新增可选 --source-closed-octaves。生产74文件冻结，完整源码快照保留。保留自由华彩记谱，不声明固定演奏时长；明确印出的连音仍需按源图保留。</p>
<aside>全曲表情、连线、符梁排版尚未完全认证；最新新谱102/202明确说明还不能承诺任意谱51/51、华彩不漏音或节奏全对。下一步围绕Op.55真实印刷连音、持音声部及缺/多音建立源图证据，首次失败不得覆盖。</aside>
<h2>结果文件</h2><p><a href="round29/final-verification.json">本轮最终验证</a> · <a href="round29/entrypoints-final/op62-on/page-06/source.candidate.musicxml">Op.62开发结果</a> · <a href="round29/unseen-op55no2/first-page-evaluation.json">Op.55首次失败</a> · <a href="round29/unseen-op55no2/first-inference-frozen-result.json">首次封存</a> · <a href="round29/REPRODUCE.md">复跑</a> · <a href="round29/HANDOFF.md">交接</a> · <a href="report-round28.html">上一轮</a></p><p class="muted">Noctave / NIFC / chopinscores，CC BY4.0；<a href="round29/unseen-op55no2/source.json">源谱许可记录</a>。最初Op.53的51项检查与242个华彩音不等于全曲无错认证。</p></html>'''
targets=re.findall(r'(?:href|src)="([^"]+)"',report)
assert all((ROOT/p).exists()for p in targets if not p.startswith(('http','#'))),[p for p in targets if not(ROOT/p).exists()]
for name in ['report.html','report-round29.html']:(ROOT/name).write_text(report,encoding='utf-8')
readme=ROOT/'README.md';old=readme.read_text(encoding='utf-8')
header='''## 当前检查点：第29轮（2026-11-12）

通用目标未完成。最新冻结Op.55 No.2最后整页第58–67小节，首次严格/独立102/202、5/10小节全对，输出201音。取得源PDF和参考前冻结133文件、首次识别封存后才取参考，候选SHA保持。初次评价误取9小节已纠正，错误中间记录保留。不能用旧开发成功替代本次失败。

新增 `--source-closed-octaves`，源图严格否定符梁拐角假音头，再按完整候选身份原子传递已证明八度。Op.62开发后155/155、9/9，原首次143/155保持；33页回归32页保持，Op.53第14页另5音源图核准。16/16反证。最终完整入口5次及先前6次无事务验证，重复归一化误增还原号已捕获修复；最终保留所有非八度字段。74项冻结及源码在round29。书写/实响155及488核验不等于全表达或488音识别认证。

当前 [报告](report.html)、[验证](round29/final-verification.json)、[开发MusicXML](round29/entrypoints-final/op62-on/page-06/source.candidate.musicxml)、[首次新谱失败](round29/unseen-op55no2/first-page-evaluation.json)、[复跑](round29/REPRODUCE.md)、[交接](round29/HANDOFF.md)。Op.15旧232/237保持、4八度歧义不强改。下一步Op.55印刷连音/持音多声部/缺多音，保留首次冻结失败。自由华彩不宣称固定演奏时长，全表达和更多未见谱待验证。

以下保留历史，以本段为当前。

---

'''
if not old.startswith('## 当前检查点：第29轮'):readme.write_text(header+old,encoding='utf-8')
print(json.dumps({'round':29,'all_report_targets_exist':True,'latest_first_test':[102,202],'op62_development':[155,155],'general_goal_complete':False}))
