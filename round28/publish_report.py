"""Keep a newly failed unseen test prominent alongside genuine reusable fixes."""
import html,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def load(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))
r=load('round28/final-verification.json');un=load('round28/unseen-op62/first-page-evaluation.json');native=load('round28/unseen-op62/native-first-results.json')
summary={'round':28,'date':'2026-11-12','general_goal_complete':False,'status':'arpeggio integrated and reusable on two other pages; new frozen Op62No1 unseen test failed143/155','verification':r,'previous_summary':'evaluation-summary-round27.json','first_old_frozen_failure':'round20/first-page-evaluation.json','new_frozen_unseen_failure':'round28/unseen-op62/first-page-evaluation.json'}
for name in ['evaluation-summary.json','evaluation-summary-round28.json']:(ROOT/name).write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
table=[]
for a,b in zip(un['comparisons'][1]['rows'],native['rows']):
    n=b['actual_playback']['candidate'];table.append('<tr>'+''.join('<td>'+html.escape(str(v))+'</td>'for v in[a['source_label'],a['expected_notes'],a['strict_matches'],n['exact_matches'],'通过'if n['timed_events_equal']else'未通过'])+'</tr>')
report='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>跨谱识别实测 · 琶音复用与新未见测试</title>
<style>body{max-width:1100px;margin:36px auto;padding:0 24px;font:17px/1.7 system-ui,sans-serif;color:#20323f}h1{font-size:30px}h2{font-size:23px;margin-top:30px}aside{background:#fff2dc;border-left:5px solid #ae6a0a;padding:16px}.pass{background:#eaf6ee;border-left:5px solid #348050;padding:16px}table{border-collapse:collapse;width:100%;font-size:15px}td,th{border:1px solid #d5dee6;padding:8px;text-align:left}th{background:#f0f4f7}img{max-width:100%;border:1px solid #d5dee6}a{color:#165b9d}code{background:#eff3f6;padding:2px 4px}.muted{color:#536372}.score{width:900px;max-width:100%}</style>
<h1>琶音修正已跨谱生效；新的冻结未见测试仍未通过</h1><p class="muted">2026-11-12 · 第28轮 · homr + 源图复核</p>
<aside><b>通用无错目标尚未实现。</b>新选《夜曲》Op.62 No.1最后一整页：输出155音与参考数量一致，严格记谱及独立播放均143/155，7/9小节完全一致，整页失败。既有开发页则因琶音成员记号补齐，提高到原始实际播放232/237；两者严格分开。</aside>
<h2>新的未见测试如何冻结</h2><p>取得新谱及其参考前，冻结131项代码/模型/字体文件并预选“最后PDF页”。下载6页源PDF后，不挑片段，直接识别第6页的86–94小节。封存候选、核验全部SHA未变之后，才下载配套MusicXML用于评价。本轮测试保持首次原文件和全部失败记录；没有用参考重新生成首次结果。</p>
<img class="score" src="round28/unseen-op62/last-page-preview.png" alt="新冻结测试的Op62No1最后一整页，标签86至94">
<table><tr><th>原谱小节</th><th>参考音数</th><th>严格记谱匹配</th><th>独立播放匹配</th><th>有时值事件全对</th></tr>'''+''.join(table)+'''</table>
<p>12处未匹配全部涉及第87、88小节八度。前置八度候选实际已提出12音修正，但一处符梁拐角被分割为极小音头，发布检查据此判定“有源音未被模型识别”，撤回整段八度修正。该诊断来自源图与本地检查记录，尚未修复或计分。</p>
<img src="round28/unseen-octave-probe/head-95.png" alt="被分割器误标为极小音头的实际符梁拐角">
<p>冻结候选保持143/155，不因后续开发改变。下一步应验证假音头排除条件及前置已证明八度向最终候选的传递，而不是照参考把12音强改。</p>
<h2>本轮已完成的可复用琶音修复</h2><p class="pass">原有Op.15 No.2开发页第60小节的三音和弦，只给最高音写了arpeggiate，低中两音漏记号。源图有真实波浪线、三个实际音头及共享符干；现在为两个漏标成员补记号，不写固定数字延迟。独立导入第60小节28/28，所有音高、数值起音与记谱时值保持。</p>
<p>开发页原始播放232/237、9/11小节一致；去装饰音书写时轴233/237、10/11。评价副本统一速度40或120也为233/237，但不把参考速度写进输出，原始232/237仍保留。剩余四个八度歧义及源速度/全表情未解决，旧开发成绩不等于新未见谱成功。</p>
<img class="score" src="round28/rendered/source60.svg" alt="实际候选渲染，左手三音共享琶音记号；既有右手符梁排版尚未全部恢复">
<p>实际渲染可见琶音记号；旧右手的符梁/连音显示仍与原图不完全一致。独立播放28/28不能证明全图排版或所有表情无误。</p>
<h2>其他谱和完整入口</h2><table><tr><th>范围</th><th>结果与边界</th></tr><tr><td>生产33页真实源图推理</td><td>31页保持；Op.53第7页第8小节和第13页第10小节各补一个和弦的两个成员记号</td></tr><tr><td>两个真实跨谱变化</td><td>均目视原图波浪线和三音和弦，全部音高/起音/时值保持；除2个arpeggiate之外XML保持</td></tr><tr><td>9次完整生产入口</td><td>新页关闭/开启、原旧页保持、两个变化页及第13页关闭/开启均完成，仅出现核准的记号变化</td></tr><tr><td>当前生产16项反证</td><td>16/16：图像/几何平移、真实波浪/音头/符干擦除、直线替代、已有音高/时值/和弦角色及不琶音/方向保护</td></tr></table>
<p>新增可选 <code>--source-arpeggios</code>；识别不读参考，不改固定演奏延迟。已有明确方向或不琶音语义时拒绝覆盖。33页保持或少数正确修复不代表33页全部逐音认证。</p>
<img src="round27/arpeggio-reuse-crops/op53-page-07.png" alt="Op53第7页实际源图中的琶音和弦"><img src="round27/arpeggio-reuse-crops/op53-page-13.png" alt="Op53第13页实际源图中的琶音和弦">
<aside>当前有真实复用修复，也有新的失败证据。全谱八度、源速度、延音/连线/表情、排版和更多未见谱仍需继续验证，不能宣布任意谱51/51或节奏全对。</aside>
<h2>文件与复跑</h2><p><a href="round28/entrypoints/new-page-on/page-04/source.candidate.musicxml">当前开发页MusicXML</a> · <a href="round28/final-verification.json">最终验证与SHA</a> · <a href="round28/REPRODUCE.md">复跑说明</a> · <a href="round28/unseen-op62/first-page-evaluation.json">新谱首次冻结评价</a> · <a href="round28/unseen-op62/first-inference-frozen-result.json">新谱封存记录</a> · <a href="round28/production-reuse-verification.json">生产跨谱验证</a> · <a href="report-round27.html">上一轮结果</a></p><p class="muted">Noctave源谱CC BY4.0，NIFC/chopinscores署名；<a href="round28/unseen-op62/source.json">新谱来源与许可</a>。首次旧Op.15失败、所有历史开发结果及新Op.62失败均保留。</p></html>'''
for name in ['report.html','report-round28.html']:(ROOT/name).write_text(report,encoding='utf-8')
targets=re.findall(r'(?:href|src)="([^"]+)"',report);assert all((ROOT/p).exists()for p in targets if not p.startswith(('http','#')))
readme=ROOT/'README.md';old=readme.read_text(encoding='utf-8')
if not old.startswith('## 当前检查点：第28轮'):
    header='''## 当前检查点：第28轮（2026-11-12）

目标active未完成。新冻结未见Op62No1最后第6页（labels86–94）首次严格/独立143/155、7/9完整，155输出与参考同数仍失败。取得PDF/reference前冻结131项，首次infer完SHA不变且candidate封存后才取ref；原candidate不改。12mismatch全是octave，前置repair已propose12但source极小beamcorner假head使whole-spanpublicationgate拒绝，尚未修。

已集成可复用 `--source-arpeggios`：source波浪line+3actualhead/sharedstem证明，补齐chord2成员arpeggiate，不改note数值时轴或fixedperformance delays。开发Op15页第60native28/28，整页actual232/2379bars、written233/23710bars，共同tempoevaluation也233。原4octave歧义和tempo/全表达仍在。生产33页31保持、Op53p7/p13各补2member；9fullentryruns仅expectedXML变化，所有symbolicevents保持，16/16productioncontrols。72项冻结及code在round28。

当前 [报告](report.html)、[开发MusicXML](round28/entrypoints/new-page-on/page-04/source.candidate.musicxml)、[最终验证](round28/final-verification.json)、[复跑](round28/REPRODUCE.md)、[交接](round28/HANDOFF.md)、[新冻结失败](round28/unseen-op62/first-page-evaluation.json)。不以旧开发成功替代unseen成功。三张actual渲染已查看：arpeggio可见但旧beam/tupletdisplay仍缺，截取context/clef也有限，不能称全engraving正确。下一步假head否定证据+已验证octave传递，保留131冻结记录；前置octavecandidate也不是publication自动许可。

以下保留历史，以本段为当前。

---

'''
    readme.write_text(header+old,encoding='utf-8')
print(json.dumps({'round':28,'development_actual':232,'new_frozen_unseen':[143,155],'unseen_whole_page_pass':False,'all_local_report_targets_exist':True,'general_goal_complete':False}))
