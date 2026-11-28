import html,json,re,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round31';load=lambda p:json.loads((ROOT/p).read_text(encoding='utf-8'));v=load('round31/checkpoint-verification.json');ev=load('round31/xml-evaluation.json');assert v['experimental_prototype_not_production_integration'];reg=v['regression_progress']
rows=''.join('<tr>'+''.join('<td>'+html.escape(str(x))+'</td>'for x in [r['source_label'],r['expected'],r['observed'],r['strict_matches'],r['native_matches'],'通过'if r['complete']else'源文件分歧'])+'</tr>'for r in ev['rows'])
report='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>第31轮实验：持音与五连音</title><style>body{max-width:1050px;margin:36px auto;padding:0 24px;font:17px/1.7 system-ui;color:#20323f}aside{background:#fff2dc;border-left:5px solid #ae6a0a;padding:16px}h1{font-size:30px}h2{font-size:23px}table{border-collapse:collapse;width:100%}td,th{border:1px solid #d5dee6;padding:8px}img{max-width:100%}a{color:#165b9d}.muted{color:#536372}</style>
<h1>持音与五连音实验提高到201/202</h1><p class="muted">2026-11-12 · 第31轮实验检查点 · 主流程仍是第30轮</p>
<aside><b>通用目标尚未完成，实验还未合入主流程。</b>最新真正冻结新谱首次仍为102/202、5/10小节；此前开发122/202，本轮实验201/202、9/10小节，输出202音。看过失败后的开发不是新的盲测成功。33页回归正在进行，截止此报告验证'''+str(reg['completed'])+'''/33页；<a href="round31/regression-0/results.json">进度1</a>、<a href="round31/regression-1/results.json">进度2</a>。</aside>
<h2>实际源图与本轮修复</h2><p>第59小节开头上下两个音头被合成一个；实际短加线遮住了两个椭圆之间的分界。新分离检查要求两个真实实心区域各有独立相反符干，随后把上方持音从错误的下方符梁连接中分开。一组漏检的左手短符梁也由独立符干端点和连续厚线证实。</p><img src="round31/source59.png" alt="源图59小节：上方持音、下方五连音和左手独立伴奏">
<p>两手独立完整源图声部与对齐起音，确定印刷5的实际5:3。第59小节34/34，第60小节35/35，第61小节32/32；原有持音恢复，缺音补齐，左手三个无实际音头的模型音分别通过真实空槽与完整时序证据排除。重复末音上的相同连线终点合并到实际音符。其余7小节音符事件保持。</p>
<table><tr><th>原谱小节</th><th>参考</th><th>输出</th><th>严格字段</th><th>独立导入</th><th>状态</th></tr>'''+rows+'''</table>
<h2>剩余1音：PDF与配套XML分歧</h2><p>第63小节的低音在PDF中印成降E3，而配套MusicXML实响为降E4。候选保留PDF降E3，严格/独立成绩仍201/202。原谱裁图如下，不能靠改成参考八度凑满分。</p><img src="round31/source63-preview.png" alt="第63小节源图低音对应降E3">
<p>用此前独立构建并冻结的Verovio八度线补丁重新测试：旧导入器把参考降E4显示为降E3，补丁后显示降E4；同一旧缺陷又把候选降E3显示为降E2，补丁后显示降E3。实响均保持。两份文件补丁后书写/实响八度均202/202。这与源PDF存在同类渲染缺陷一致，但尚未证明PDF的具体生成程序；渲染修复不计作识别分数提高。</p>
<h2>实际候选渲染</h2><img src="round31/rendered/after-patched.png" alt="当前实际MusicXML经已验证补丁导入后渲染，持音和五连音可见"><p>这张展示图经固定补丁导入，渲染路径和中间文件均保留。源拍号上下文仍未从完整PDF继承，候选依旧模型6/4；全表情、连线和版面没有全部认证。</p>
<h2>已完成的检查与后续</h2><p>最终版本12/12反证：擦除印刷5、符梁、真实头部、持音符干或单个椭圆均拒绝相应修复；插入实际符号或头部、陈旧图像/候选、额外音符上的受保护表情均拒绝。原有tenuto保留、完整重放与重复应用逐字节保持。表达检查另证明一处冗余相同连线终点的合并，其余原有非连音表达保留。生产75文件保持，本轮3个实验文件已冻结。</p>
<aside>还需要完成33页回归、合入可选流程并验证完整入口，然后做新的未见谱验证。当前不宣布任意谱51/51或全谱无错。自由华彩继续不声明固定演奏时长。</aside>
<p><a href="round31/op55-development.musicxml">实验MusicXML</a> · <a href="round31/checkpoint-verification.json">检查点验证</a> · <a href="round31/xml-evaluation.json">逐小节评价</a> · <a href="round31/export-audit.json">导出与音符去留证据</a> · <a href="round31/publisher-octave-diagnosis/results.json">渲染分歧实测</a> · <a href="round31/HANDOFF.md">交接</a> · <a href="report-round30.html">当前主流程报告</a></p><p class="muted">Noctave / NIFC / chopinscores，CC BY4.0；<a href="round29/unseen-op55no2/source.json">源谱许可</a>。所有首次失败与旧开发结果保持。</p></html>'''
targets=re.findall(r'(?:href|src)="([^"]+)"',report);assert all((ROOT/p).exists()for p in targets if not p.startswith(('http','#')))
for name in ['report.html','report-round31-experimental.html']:(ROOT/name).write_text(report,encoding='utf-8')
summary={'round':31,'experimental':True,'production_round':30,'production75_files_unchanged':True,'general_goal_complete':False,'verification':v,'current_report':'report-round31-experimental.html','previous_production_summary':'evaluation-summary-round30.json'}
for name in ['evaluation-summary.json','evaluation-summary-round31-experimental.json']:(ROOT/name).write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
readme=ROOT/'README.md';old=readme.read_text(encoding='utf-8');header='''## 当前实验检查点：第31轮（2026-11-12）

目标未完成，主流程仍第30轮、75文件保持。本轮仅round31实验原型：Op.55严格/独立201/202，9/10小节，输出202音；源59–61分别34/34、35/35、32/32，其他7小节事件保持。首次冻结仍102/202，原SHA不改，不称新盲测成功。

实际相反符干分离合并音头、短符梁回读、完整源声部列证明5:3，持音独立保留。三空槽模型音排除，重复末音连线终点合并。最终反证12/12、字节幂等、旧表达除相同重复stop合并外保持；3实验文件冻结。33页回归进行中，尚未合入入口，不能先宣布全部回归通过。

源63剩余分歧：PDF低音印Eb3，publisher XML实响Eb4。固定PR4542二进制证实旧导入参考打印Eb3、补丁打印Eb4；候选Eb3旧打印Eb2、补丁打印Eb3，实响不变。与同类PDF渲染缺陷一致，生成程序未证；不照参考强改，不把渲染修复计入OMR。

[实验报告](report-round31-experimental.html)、[实验MusicXML](round31/op55-development.musicxml)、[检查点验证](round31/checkpoint-verification.json)、[交接](round31/HANDOFF.md)、[主流程第30轮](report-round30.html)。继续33页回归、可选生产集成/完整入口和真正新谱验证。拍号/全表达未认证，自由华彩无固定演奏时长声明。

以下保留历史。

---

'''
if not old.startswith('## 当前实验检查点：第31轮'):readme.write_text(header+old,encoding='utf-8')
code=OUT/'code';code.mkdir(exist_ok=True)
for name in ['physical_roles.py','source_role_geometry.py','export_roles.py']:shutil.copy2(OUT/name,code/name)
print(json.dumps({'round':31,'experimental':True,'score':[201,202],'first_frozen_still':[102,202],'regression_completed':reg['completed'],'regression_total':33,'production_unchanged':True,'all_local_report_links_exist':True,'general_goal_complete':False}))
