import hashlib,html,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round39';load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'));sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
full=load(OUT/'full-entrypoint-verification.json');assert full['actual_complete_pdf_pages']==4 and full['all92_production_files_unchanged']and full['actual_assembled_xml_matches_independent_guarded_export']
off=load(OUT/'disabled-verification.json');assert off['new_flag_disabled']and off['candidate_bytes_match_round38']and off['all92_hashes_unchanged']
controls=load(OUT/'production-controls/results.json');assert controls['passed']==19 and controls['all_passed']
reg=[load(OUT/f'production-regression-{i}/results.json')for i in [0,1]];assert sum(r['completed']for r in reg)==33 and all(r['completed']==r['total']for r in reg)and all(not row['proposals']for r in reg for row in r['rows'])
modules=['source_contested_support.py','source_contested_clock.py','source_contested_export.py'];assert all(sha(OUT/name)==sha(ROOT/'rhythm'/name)for name in modules)
oldstack=load(ROOT/'round38/stack-final-frozen.json');assert len(oldstack)==150
for r in oldstack:
    p=Path(r['path']);check=OUT/'before-integration/run_free_cadenza.py'if p==ROOT/'run_free_cadenza.py'else p;assert sha(check)==r['sha256']
frozen=load(OUT/'production-frozen.json');assert len(frozen)==92 and all(sha(r['path'])==r['sha256']for r in frozen)
paths={Path(r['path'])for r in oldstack}|{ROOT/'rhythm'/name for name in modules};assert len(paths)==153
stack=[{'path':str(p),'sha256':sha(p)}for p in sorted(paths)];(OUT/'stack-final-frozen.json').write_text(json.dumps(stack,indent=2))
for r in frozen:
    p=Path(r['path'])
    if p.suffix=='.py':
        t=OUT/'code-production'/p.relative_to(ROOT);t.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,t)
seal=load(ROOT/'round34/unseen-new-work/all-pages-first-inference-seal.json');assert len(seal['pages'])==4 and all(sha(r['candidate'])==r['candidate_sha256']for r in seal['pages'])
assert load(OUT/'export-audit.json')['all_surviving_pitched_note_nodes_identical']
result={'round':39,'date':'2026-11-12','production_files':92,'final_full_stack_files':153,'flag':'--source-contested-role','default_enabled':False,'all4_original_pdf_pages_reran':True,'actual_output_matches_independent_guarded_export':True,'source13_single_stem_quarter_retained_extra16th_removed':True,'source13_strict_and_native':[23,23],'all_other_event_fields_and_surviving_pitched_nodes_preserved':True,'three_complete_source_clocks':['4','4','4'],'strict_full_score':full['strict'],'native_per_bar':full['native_per_bar'],'actual_whole_native':{k:v for k,v in full['native_whole_document'].items()if k not in ['missing','extra']},'controls':[19,19],'actual33_old_sources_zero_proposals':True,'new_flag_disabled_actual_page1_matches_round38_bytes':True,'first4_sealed_predictions_unchanged':True,'post_reference_development_not_unseen_success':True,'first_unseen_strict':[1029,1103],'remaining_source_measures':[19,42,43,44],'full_score_pass':False,'full_expressions_layout_certified':False,'general_goal_complete':False,'candidate':full['candidate'],'candidate_sha256':full['candidate_sha256']}
(OUT/'final-verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
summary={'round':39,'date':'2026-11-12','general_goal_complete':False,'verification':result,'previous_summary':'evaluation-summary-round38.json','last_genuine_first_test':'round34/unseen-new-work/first-document-evaluation.json','report':'report-round39.html'}
for name in ['evaluation-summary.json','evaluation-summary-round39.json']:(ROOT/name).write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
table=''.join('<tr>'+''.join('<td>'+html.escape(str(v))+'</td>'for v in [r['source_label'],r['expected'],r['observed'],r['strict_matches'],r.get('native',{}).get('matches'),'通过'if r['strict_complete']and r.get('native',{}).get('complete')else'未全对'])+'</tr>'for r in full['rows'])
report='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>额外音符归属修复：46/50小节通过</title><style>body{max-width:1100px;margin:36px auto;padding:0 24px;font:17px/1.7 system-ui;color:#20323f}aside{background:#fff2dc;border-left:5px solid #ae6a0a;padding:16px}.pass{background:#eaf6ee;padding:16px}table{border-collapse:collapse;width:100%}td,th{border:1px solid #d5dee6;padding:7px}img{max-width:100%}a{color:#165b9d}h1{font-size:30px}h2{font-size:23px}.muted{color:#536372}</style>
<h1>额外音符归属修复：门德尔松46/50小节通过</h1><p class="muted">2026-11-12 · 第39轮 · 原始四页PDF完整重新运行</p>
<p class="pass">原谱第13小节现23/23音高、谱表、起音、时值与独立播放一致。全曲严格匹配1079/1103、输出1104音，46/50小节完全匹配；含反复播放1355匹配/1383输出/1382参考。上轮为45/50小节与1385播放事件；本轮消除一个多余音，因反复播放两次，整首减少两个多余事件。正确匹配数没有增加。</p>
<aside><b>尚未全曲正确，也没有通用无错保证。</b>第19、42、43、44小节仍存在错误。当前是取得参考之后的开发验证，不能称另一轮盲测成功。真正首次严格1029/1103及其四页文件仍封存。原肖邦51/51检查与242/242华彩结果仍只覆盖原有范围。</aside>
<h2>为什么这个音可以删除</h2><img src="round39/source13-full.png" alt="原谱13小节：完整三个声部和末拍单符干四分音符"><p>模型同时输出同音高、同谱表、同起点的四分音符与十六分音符，旧匹配器把唯一真实音头分给了十六分音符。新流程先独立读取实际音头、谱号下的音高格、符干和书写值；只有唯一音头是单符干四分音符、没有第二根符干、附近没有其他可容纳该十六分音符的音头，才把归属交还真实四分音符。</p>
<p>删除还要求快速伴奏、上方旋律、下方低音三条声部分别独立读满4拍，所有实际同时列一致，现有其他音符的时序和值无需修改。八分休止由字形证明，十六分音符的旗/梁分组由实际源图证明。参考答案、目标音符数量、作品名均不参与删除条件。此处删除一个预测角色，不删除真实四分音符。</p>
<h2>保护措施和实际测试</h2><p>19/19保护检查通过，包括擦除音头/符干/休止/独立快速和慢速符干、添加第二根符干或重复音头、改变候选音高/书写值/休止/音数、给额外音添加连线标记、陈旧源图拒绝、重复执行保持字节及实际带符尾音不能被当成裸四分音符。初始符尾排除测试确实发现风险，修复后保留失败记录并重跑全部测试。</p>
<p>生产代码另对33张既有谱页实际重读，零修改建议。这表示本规则没有改动这些旧候选，不代表旧候选所有音符正确。全部剩余音符节点、其他事件的音高/时序/声部/谱表字段保持，未修改小节保持；只将额外音的时间占位改为无声前移，保留其他声部位置。</p>
<p>新可选参数<code>--source-contested-role</code>默认关闭。原始四页实际重跑并与独立受保护导出XML一致；关闭新参数重跑第一页，输出与第38轮字节一致。92生产文件、153项完整栈及源码快照已冻结，最初四页封存文件SHA保持。</p>
<h2>50小节全部评价</h2><table><tr><th>原谱小节</th><th>参考音数</th><th>输出音数</th><th>严格匹配</th><th>独立播放匹配</th><th>状态</th></tr>'''+table+'''</table>
<h2>结果文件</h2><p><a href="round39/full-entrypoint-assembled.musicxml">当前整首MusicXML（仍含已知错误）</a> · <a href="round39/full-entrypoint-verification.json">实际完整流程核验</a> · <a href="round39/final-verification.json">最终检查点</a> · <a href="round39/REPRODUCE.md">复跑</a> · <a href="round39/HANDOFF-FINAL.md">交接</a> · <a href="report-round38.html">上轮报告</a></p>
<aside>下一步继续处理19/42/43/44小节，再冻结新版测试未参与开发的新谱。所有表情、跨页连线和版面仍未认证。自由华彩继续不擅自声明固定演奏时长。</aside></html>'''
for name in ['report.html','report-round39.html']:(ROOT/name).write_text(report,encoding='utf-8')
header='''## 当前检查点：第39轮争用音头的额外预测角色（2026-11-12）

通用目标未完成。新默认关闭参数`--source-contested-role`；唯一真实单符干四分音符被额外十六分音符抢占，源图三条独立4拍声部完整证明后仅删除额外角色，保留真实四分音符。第13小节23/23通过；完整50小节现46/50通过，严格1079/1103、输出1104；含反复整首1355匹配/1383输出/1382参考，仍失败。

19/19保护检查、33真实旧图零proposal；92生产/153完整栈冻结；原始四页PDF重跑与独立受保护导出XML一致，关闭新参数重跑第一页与第38轮字节一致。所有其余事件和存续音符节点保持。封存首次与所有初始失败保留。取得参考后开发，不是新谱盲测成功。

剩余第19/42/43/44小节；全表达、版面与进一步冻结后新谱测试未完成。

[报告](report-round39.html)、[整首候选](round39/full-entrypoint-assembled.musicxml)、[核验](round39/final-verification.json)、[复跑](round39/REPRODUCE.md)、[交接](round39/HANDOFF-FINAL.md)。

以下保留历史，以本段为当前。

---

'''
p=ROOT/'README.md';old=p.read_text(encoding='utf-8')
if not old.startswith('## 当前检查点：第39轮'):p.write_text(header+old,encoding='utf-8')
print(json.dumps({k:result[k]for k in ['round','production_files','final_full_stack_files','strict_full_score','actual_whole_native','remaining_source_measures','general_goal_complete']},indent=2))
