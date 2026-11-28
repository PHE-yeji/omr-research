import hashlib,html,json,re,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round40';load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'));sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();full=load(OUT/'full-entrypoint-verification.json');assert full['actual_complete_pdf_pages']==4 and full['all95_production_files_unchanged']and full['actual_output_matches_independent_development_xml'];off=load(OUT/'disabled-verification.json');assert off['new_flag_disabled']and off['candidate_bytes_match_round39']and off['all95_hashes_unchanged'];controls=load(OUT/'production-controls/results.json');assert controls['passed']==25 and controls['all_passed'];reg=[load(OUT/f'production-regression-{i}/results.json')for i in [0,1]];assert sum(r['completed']for r in reg)==33 and all(r['completed']==r['total']for r in reg)and all(not row['proposals']for r in reg for row in r['rows'])
modules=['source_mixed_lobes.py','source_mixed_clock.py','source_mixed_export.py'];assert all(sha(OUT/name)==sha(ROOT/'rhythm'/name)for name in modules);old=load(ROOT/'round39/stack-final-frozen.json');assert len(old)==153
for r in old:
    p=Path(r['path']);check=OUT/'before-integration/run_free_cadenza.py'if p==ROOT/'run_free_cadenza.py'else p;assert sha(check)==r['sha256']
frozen=load(OUT/'production-frozen.json');assert len(frozen)==95 and all(sha(r['path'])==r['sha256']for r in frozen);paths={Path(r['path'])for r in old}|{ROOT/'rhythm'/name for name in modules};assert len(paths)==156;stack=[{'path':str(p),'sha256':sha(p)}for p in sorted(paths)];(OUT/'stack-final-frozen.json').write_text(json.dumps(stack,indent=2))
for r in frozen:
    p=Path(r['path'])
    if p.suffix=='.py':t=OUT/'code-production'/p.relative_to(ROOT);t.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,t)
seal=load(ROOT/'round34/unseen-new-work/all-pages-first-inference-seal.json');assert len(seal['pages'])==4 and all(sha(r['candidate'])==r['candidate_sha256']for r in seal['pages']);content=load(OUT/'export-audit.json');assert content['surviving_pitch_and_expression_children_preserved']and content['unaffected_measures_xml_preserved']
result={'round':40,'date':'2026-11-12','production_files':95,'final_full_stack_files':156,'flag':'--source-mixed-clock','default_enabled':False,'all4_original_pdf_pages_reran':True,'actual_output_matches_independent_development_xml':True,'source19_strict_and_native':[24,24],'separated_actual_hollow_and_filled_bodies':True,'unowned_C5_already_existed_not_synthesized':True,'source_proved_natural_carry_and_empty_new_slot':True,'removed_surplus_roles':2,'added_source_roles':1,'source_complete_independent_clocks':['4','4','4'],'surviving_pitch_and_expression_children_preserved':True,'unaffected_measures_xml_preserved':True,'strict_full_score':full['strict'],'native_per_bar':full['native_per_bar'],'actual_whole_native':{k:v for k,v in full['native_whole_document'].items()if k not in ['missing','extra']},'controls':[25,25],'actual33_old_source_pages_zero_proposals':True,'new_flag_disabled_actual_page2_matches_round39_bytes':True,'first4_sealed_predictions_unchanged':True,'post_reference_development_not_unseen_success':True,'remaining_source_measures':[42,43,44],'full_score_pass':False,'full_expressions_layout_certified':False,'general_goal_complete':False,'candidate':full['candidate'],'candidate_sha256':full['candidate_sha256']}
(OUT/'final-verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');summary={'round':40,'date':'2026-11-12','general_goal_complete':False,'verification':result,'previous_summary':'evaluation-summary-round39.json','last_genuine_first_test':'round34/unseen-new-work/first-document-evaluation.json','report':'report-round40.html'}
for name in ['evaluation-summary.json','evaluation-summary-round40.json']:(ROOT/name).write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
table=''.join('<tr>'+''.join('<td>'+html.escape(str(v))+'</td>'for v in [r['source_label'],r['expected'],r['observed'],r['strict_matches'],r.get('native',{}).get('matches'),'通过'if r['strict_complete']and r.get('native',{}).get('complete')else'未全对'])+'</tr>'for r in full['rows'])
report='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>粘连音头和混合时值：47/50小节通过</title><style>body{max-width:1100px;margin:36px auto;padding:0 24px;font:17px/1.7 system-ui;color:#20323f}aside{background:#fff2dc;border-left:5px solid #ae6a0a;padding:16px}.pass{background:#eaf6ee;padding:16px}table{border-collapse:collapse;width:100%}td,th{border:1px solid #d5dee6;padding:7px}img{max-width:100%}a{color:#165b9d}h1{font-size:30px}h2{font-size:23px}.muted{color:#536372}</style>
<h1>粘连音头和混合时值：门德尔松47/50小节通过</h1><p class="muted">2026-11-12 · 第40轮 · 原始四页PDF完整重新识别</p>
<p class="pass">第19小节现24/24音高、谱表、起音、时值和独立播放全部匹配。全曲严格1085匹配/1103输出/1103参考，47/50小节完整匹配；逐小节独立播放同样1085匹配。包含反复的整首播放1361匹配/1382输出/1382参考。上轮46/50，严格1079匹配；本轮修复6项正确事件，消除两个额外预测并恢复一个未分配的真实音符。</p>
<aside><b>总数相等仍不是全曲正确。</b>第42、43、44小节仍有错误。含反复播放仍有21个应有的时间事件未匹配，并有21个多余/错误时间事件；不能把它们直接解释为21个漏音。本轮是取得参考后的开发验证，未宣称新谱盲测成功或通用无错。</aside>
<h2>原图中的粘连实心和空心音头</h2><img src="round40/merged-original.png" alt="实际扫描中的相邻实心和空心音头粘连"><p>左端实际存在两个相邻的音头：空心二分音符和实心十六分音符。分割器将它们合成一个位置居中的大块，两个模型音符因此都没有对应。新局部读取让通用字体的空心/实心字形在实际尺寸下竞争，必须同时有足够可见像素、明确类别差距和各自相反的实际符干。该分离不改变其他流程的分割结果。</p>
<p>此外，末尾C5音头原本已经被分割器检测到，只是没有分配给任何模型音符；本轮恢复其角色，未凭目标音数合成音头。它的还原记号来自原图之前同音高的真实还原号及当前记号空隙证明，遇到不明墨迹即拒绝沿用。只屏蔽已经证明的当前符干窄带，不屏蔽任意疑似记号区域。</p>
<h2>三条独立声部证明同一小节时序</h2><img src="round39/next-source19.png" alt="原谱第19小节完整声部"><p>快速跨谱表伴奏、上方混合四分/八分音符旋律、下方两个二分音符分别独立得到4拍，并在所有同时起音的原图列一致。快速和慢速两种实际符梁都需完整证明。由此纠正末尾F♯5/E5的八分时值、错位的起点，并显式处理两个额外预测。保留音符的音高写法及连线等表达子节点不变，未修改小节的XML保持一致。</p>
<h2>保护和回归</h2><p>25/25生产保护检查通过：擦除实心/空心音头、符干、符梁、实际未分配音头、前方还原号，填实空心、插入不明记号墨迹、重复大块、空白图、陈旧源图/缓存均受到检查；候选的音高/时值/音数/休止/上下文改变以及给额外音加入连线标记会拒绝事务，存续表达保持，重复执行字节保持，输出通过结构校验。</p>
<p>同一生产代码实际重读33张既有源图，零修改建议；这不表示旧候选的所有音符正确。原始四页重跑结果与独立受保护导出XML一致，其余三页字节保持。关闭新参数重新处理第二页，与第39轮字节一致。95生产文件、156项完整栈及源码快照冻结；四份最初封存候选保持。</p>
<p>默认关闭参数<code>--source-mixed-clock</code>已接入。初始字形遮罩越界、期望库存中的记号差异和测试选错注释目标等失败均保留；修复后重跑最终保护与旧谱回归。</p>
<h2>50小节全部评价</h2><table><tr><th>原谱小节</th><th>参考音数</th><th>输出音数</th><th>严格匹配</th><th>独立播放匹配</th><th>状态</th></tr>'''+table+'''</table>
<h2>结果文件</h2><p><a href="round40/full-entrypoint-assembled.musicxml">当前整首MusicXML（仍含已知错误）</a> · <a href="round40/full-entrypoint-verification.json">实际完整流程核验</a> · <a href="round40/final-verification.json">最终检查点</a> · <a href="round40/REPRODUCE.md">复跑</a> · <a href="round40/HANDOFF-FINAL.md">交接</a> · <a href="report-round39.html">上轮报告</a></p>
<aside>下一步继续处理42/43/44小节。43的低音短符干已定位，尚未修改。全部表达与版面仍未认证；修复后还需冻结新版再测试未参与开发的新谱。原肖邦51个检查点和242个华彩音符仍只代表原有范围；无固定比例的自由华彩不声明固定演奏时长。</aside></html>'''
assert all((ROOT/p).exists()for p in re.findall(r'(?:href|src)="([^"]+)"',report))
for name in ['report.html','report-round40.html']:(ROOT/name).write_text(report,encoding='utf-8')
header='''## 当前检查点：第40轮空心/实心粘连与完整混合时值声部（2026-11-12）

通用目标未完成。新默认关闭`--source-mixed-clock`，通用实际尺寸字形分离空心/实心粘连、真实相反符干、完整三条独立4拍声部与快速/慢速符梁证明后重建。第19小节24/24通过；整首严格1085匹配/1103输出/1103参考，47/50完整小节；含反复整首1361匹配/1382输出/1382参考，仍失败。总数相等不等于无漏音或额外音。

25/25生产保护、33真实旧图零proposal；95生产/156完整栈冻结；原始四页重跑与独立受保护开发XML一致，其余三页字节保持；关闭新参数重处理第二页与第39轮字节保持。所有存续音高/表达子节点及无关小节XML保持。源图早先还原号与新记号空隙证明C5；未分配C5头原本已存在，没有凭参考补头。封存首次与初始失败保留，非盲测成功。

剩余42/43/44；43低音短符干读取门槛已定位尚未改。完整表达、版面及进一步冻结后新谱测试未完成。

[报告](report-round40.html)、[整首候选](round40/full-entrypoint-assembled.musicxml)、[核验](round40/final-verification.json)、[复跑](round40/REPRODUCE.md)、[交接](round40/HANDOFF-FINAL.md)。

以下保留历史，以本段为当前。

---

'''
p=ROOT/'README.md';previous=p.read_text(encoding='utf-8')
if not previous.startswith('## 当前检查点：第40轮'):p.write_text(header+previous,encoding='utf-8')
print(json.dumps({k:result[k]for k in ['round','production_files','final_full_stack_files','strict_full_score','actual_whole_native','remaining_source_measures','general_goal_complete']},indent=2))
