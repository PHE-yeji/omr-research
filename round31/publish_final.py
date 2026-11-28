import html,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round31';load=lambda p:json.loads((ROOT/p).read_text(encoding='utf-8'));v=load('round31/final-verification.json');ev=load('round31/xml-evaluation.json');assert v['frozen_production_files']==78 and v['final_export_replay_unchanged_pages']==33
summary={'round':31,'date':'2026-11-12','new_option':'--source-physical-role-clock','default_enabled':False,'general_goal_complete':False,'verification':v,'previous_summary':'evaluation-summary-round30.json','latest_frozen_first_test':'round29/unseen-op55no2/first-page-evaluation.json','development':'round31/xml-evaluation.json'}
for name in ['evaluation-summary.json','evaluation-summary-round31.json']:(ROOT/name).write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
rows=''.join('<tr>'+''.join('<td>'+html.escape(str(x))+'</td>'for x in [r['source_label'],r['expected'],r['observed'],r['strict_matches'],r['native_matches'],'通过'if r['complete']else'源文件八度分歧'])+'</tr>'for r in ev['rows'])
report='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>跨谱识别：持音与五连音修复</title><style>body{max-width:1080px;margin:36px auto;padding:0 24px;font:17px/1.7 system-ui;color:#20323f}aside{background:#fff2dc;border-left:5px solid #ae6a0a;padding:16px}.pass{background:#eaf6ee;padding:16px}h1{font-size:30px}h2{font-size:23px}table{border-collapse:collapse;width:100%}td,th{border:1px solid #d5dee6;padding:8px}img{max-width:100%}a{color:#165b9d}.muted{color:#536372}</style>
<h1>持音与五连音修复已接入可选流程</h1><p class="muted">2026-11-12 · 第31轮 · homr + 实际源图证据</p>
<aside><b>通用无错目标仍未完成。</b>Op.55 No.2开发文件现有202音：音符起音、时值、类型与连音比例202/202，十小节这些字段全部一致；加入音高后严格与独立导入201/202，9/10小节全对。剩余一音为PDF印降E3、配套XML实响降E4的分歧。真正首次冻结结果仍102/202，后续开发不能替代新的盲测成功。</aside>
<h2>本轮实际修复</h2><p class="pass">第59–61小节分别34/34、35/35、32/32；三处独立持音恢复、两个漏掉的五连音成员补齐，错误音高从实际音头格与变音槽重读。左手三个无实际头部的模型音通过真实空槽及完整源声部时序证明排除；重复末音的相同连线终点合并到实际音符。其余7小节音符事件保持。</p>
<img src="round31/source59.png" alt="实际第59小节：独立持音、五连音和左手伴奏"><p>开头两个真实音头被合并，短加线遮住了两个椭圆之间的分界。新分离需两个实心区域与两个独立相反符干；上方持音从误接的下方符梁中分开。一组短符梁再由实际符干端点及连续厚线证实。两手源图完整声部和对齐起音建立印刷5的5:3，不使用默认5:4或参考时序。</p>
<table><tr><th>原谱小节</th><th>参考</th><th>输出</th><th>严格字段</th><th>独立导入</th><th>状态</th></tr>'''+rows+'''</table>
<h2>已经完成的复用与保护检查</h2><table><tr><th>检查</th><th>结果与限制</th></tr><tr><td>33页实际源图推理</td><td>最终生产回放33/33保持。Arabesque两处本来正确的时序跳过重写；保持不等于33页所有音符正确</td></tr><tr><td>生产反证</td><td>12/12：擦除印刷5、实际符梁、头部、持音符干或一个椭圆；插入符号/头部、陈旧图像/候选和受保护的额外表情均拒绝相应变更。已有tenuto保留，完整序列重放和字节幂等通过</td></tr><tr><td>节拍属性保护</td><td>2/2：没有实际印刷数字，或缺少匹配数值上下文时，不将自由拍改成有拍。源60、61旧流程错误自由拍标记已恢复为已有数值上下文6/4；完整PDF原拍号尚未继承</td></tr><tr><td>完整入口</td><td>新谱关闭/开启和Op.62、旧Op.15、原华彩页共5次；捕获旧自由拍属性后保留初次文件，另重跑受影响的新谱开启入口。三旧页无新proposal，关闭路径不执行新模块，接受分支的节拍修复不影响它们</td></tr><tr><td>原有表达</td><td>除证明属于同一实际音符的重复slur-stop合并外，原有非连音音符表达保持。不能据此认证全部连线、速度或所有表情正确</td></tr><tr><td>代码与初始失败</td><td>78项生产文件冻结和源码快照；旧Op.55首次102/202及Op.62首次143/155原SHA保持。旧Op.15开发232/237及四八度歧义保持</td></tr></table>
<p>新增 <code>--source-physical-role-clock</code>，默认关闭。识别不读参考，不按曲名、小节或目标音数特判。源图与候选SHA绑定，整个逻辑声部的顺序对应、实际空槽、独立完整源时序和当前表达检查，使每一次音符去留可追溯。拒绝的事务不改动当前音符。</p>
<h2>剩余一音与已实测的上游渲染修复</h2><img src="round31/source63-preview.png" alt="第63小节实际PDF低音对应降E3"><p>PDF低音印为降E3，配套XML为实响降E4。用此前已构建并冻结的Verovio八度线补丁复核：旧导入器将参考降E4显示为降E3，补丁后显示降E4；同一缺陷又将候选降E3显示为降E2，补丁后正确显示降E3。两者实响保持，补丁后书写/实响检查均202/202。</p>
<p>这一机制与源PDF分歧一致，尚未证明该PDF的实际生成程序。当前保留PDF读数降E3，严格成绩仍201/202；修补渲染器没有给识别分数加分。不能仅为得到参考满分而把候选强改为降E4。</p>
<h2>实际最终文件渲染</h2><img src="round31/rendered/after-patched.png" alt="最终实际识别文件经已验证八度线补丁导入后渲染，持音和五连音可见"><p>图像通过固定补丁导入MusicXML后生成，完整路径和中间文件均保留。原先第60、61小节错误的自由拍属性已移除，当前仍采用模型已有6/4约定；完整源PDF拍号、速度、表情与版面尚未全部认证。无固定比例的自由华彩继续不声明固定演奏时长。</p>
<aside>下一步是完整PDF节拍上下文、全表达和进一步真正未见谱验证。当前有可复用修复与明确的失败/源文件分歧证据，仍不能承诺任意新谱51/51。</aside>
<h2>文件与复跑</h2><p><a href="round31/entrypoints-final/op55-on/page-05/source.candidate.musicxml">最终开发MusicXML</a> · <a href="round31/final-verification.json">最终验证</a> · <a href="round31/xml-evaluation.json">逐小节评价</a> · <a href="round31/production-regression-verification.json">33页生产回放</a> · <a href="round31/REPRODUCE.md">复跑说明</a> · <a href="round31/HANDOFF-FINAL.md">交接</a> · <a href="round31/publisher-octave-diagnosis/results.json">上游渲染实测</a> · <a href="round29/unseen-op55no2/first-page-evaluation.json">首次冻结失败</a> · <a href="report-round30.html">上一轮</a></p><p class="muted">Noctave / NIFC / chopinscores，CC BY4.0；<a href="round29/unseen-op55no2/source.json">源谱与许可</a>。本轮所有实验检查点、初次导出、错误属性和诊断失败均保留。</p></html>'''
targets=re.findall(r'(?:href|src)="([^"]+)"',report);assert all((ROOT/p).exists()for p in targets if not p.startswith(('http','#')))
for name in ['report.html','report-round31.html']:(ROOT/name).write_text(report,encoding='utf-8')
readme=ROOT/'README.md';old=readme.read_text(encoding='utf-8');header='''## 当前检查点：第31轮生产可选流程（2026-11-12）

通用目标未完成。新选项 `--source-physical-role-clock` 默认关闭，已完成验证。Op.55开发202音齐全：仅音符起音/时值/type/ratio202/202、10小节一致；加音高严格与独立201/202、9/10小节。源59–61为34/34、35/35、32/32，其他7小节事件保持。首次冻结仍102/202，不称新盲测成功。

实际相反符干分离合并音头、短符梁回读、完整源声部列证明5:3，持音独立恢复，空槽模型音排除与重复终点合并。33页实际源图推理和最终生产回放33/33保持；12/12识别反证、2/2节拍保护、字节幂等通过。5次初始完整入口后发现旧senza标记，保留结果并修复源60/61到原数值6/4约定，再重跑受影响入口；旧三个入口无proposal、关闭路径不执行新模块。78文件冻结及生产源码快照。

源63一音为PDF/XML分歧：PDF印Eb3、配套XML实响Eb4。固定PR4542旧/新导入复核相同机制，补丁后两者书写/实响202/202；生成程序仍未证，保留候选Eb3，识别仍201。拍号的完整PDF上下文、全表达/版面及真正新谱验证未完成。旧Op.15开发232/237及4八度歧义保持，自由华彩不声明固定演奏时长。

[报告](report.html)、[最终MusicXML](round31/entrypoints-final/op55-on/page-05/source.candidate.musicxml)、[最终验证](round31/final-verification.json)、[复跑](round31/REPRODUCE.md)、[交接](round31/HANDOFF-FINAL.md)。下一步全文拍号/全表达、旧源歧义与冻结新版本后的未见谱测试。

以下保留实验和历史记录，以本段为当前。

---

'''
if not old.startswith('## 当前检查点：第31轮生产可选流程'):readme.write_text(header+old,encoding='utf-8')
print(json.dumps({'round':31,'integrated_optional':True,'strict':[201,202],'note_rhythm':[202,202],'first_frozen_still':[102,202],'regression':[33,33],'controls':[14,14],'all_local_links_exist':True,'general_goal_complete':False}))
