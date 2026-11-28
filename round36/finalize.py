import ast,hashlib,html,json,re,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round36';UN=ROOT/'round34/unseen-new-work';load=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
full=load(OUT/'full-entrypoint-verification.json');assert full['actual_complete_pdf_pages']==4 and full['frozen83_files_unchanged']and full['other3_pages_bytes_unchanged']
controls=load(OUT/'production-controls/results.json');assert controls['all_passed']and controls['passed']==16
reg=[load(OUT/f'production-regression-{i}/results.json')for i in [0,1]];assert sum(r['completed']for r in reg)==33 and all(r['completed']==r['total']for r in reg)and all(not row['proposals']for r in reg for row in r['rows'])
disabled=load(OUT/'disabled-verification.json');assert disabled['candidate_bytes_unchanged']and disabled['all83_production_files_unchanged']
content=load(OUT/'expression-preservation.json');assert content['source_note_pitch_count_duration_type_dots_staff_preserved']and content['unchanged_measure_event_lists']==17
frozen=load(OUT/'production-frozen.json');assert len(frozen)==83 and all(sha(r['path'])==r['sha256']for r in frozen)
seal=load(UN/'all-pages-first-inference-seal.json');assert len(seal['pages'])==4 and all(sha(r['candidate'])==r['candidate_sha256']for r in seal['pages'])
oldstack=load(UN/'frozen-before-acquisition.json')
for r in oldstack:
    p=Path(r['path']);actual=OUT/'before-integration/run_free_cadenza.py'if p==ROOT/'run_free_cadenza.py'else p;assert sha(actual)==r['sha256']
func=lambda p:{n.name:ast.dump(n,include_attributes=False)for n in ast.parse(Path(p).read_text(encoding='utf-8')).body if isinstance(n,ast.FunctionDef)}
for a,b in [('source_alternating_clock.py','source_alternating_clock.py'),('overlapped_rest.py','source_overlapped_rest.py'),('export_alternating_clock.py','source_alternating_export.py')]:assert func(OUT/a)==func(ROOT/'rhythm'/b)
for r in frozen:
    p=Path(r['path'])
    if p.suffix=='.py':
        target=OUT/'code-production'/p.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target)
allpaths={Path(r['path'])for r in oldstack}|{ROOT/'rhythm'/name for name in ['source_alternating_clock.py','source_overlapped_rest.py','source_alternating_export.py']};assert len(allpaths)==144;(OUT/'stack-final-frozen.json').write_text(json.dumps([{'path':str(p),'sha256':sha(p)}for p in sorted(allpaths)],indent=2))
ev=load(OUT/'clock_only-evaluation.json');combined=load(OUT/'clock_and_volta-evaluation.json');assert ev['strict']['matches']==1060 and ev['native_per_bar']['matches']==1061;assert all(ev['rows'][mi-1]['strict_complete']and ev['rows'][mi-1]['native']['complete']for mi in [15,16]);assert [ev['rows'][mi-1]['expected']for mi in [15,16]]==[19,20]
result={'round':36,'date':'2026-11-12','new_optional_flag':'--source-alternating-clock','default_enabled':False,'production_files':83,'final_full_stack_files':144,'whole_actual_pdf_entrypoint_pages':4,'actual_full_entrypoint_matches_independent_development_export':True,'actual_other3_pages_unchanged_bytes':True,'default_off_actual_rerun_unchanged_bytes':True,'production_controls':[16,16],'old_actual_source_inference_pages':33,'old_pages_new_proposals':0,'protected_current_note_expressions_preserved':True,'unrelated_page1_measure_event_lists_preserved':17,'source_model_note_pitch_count_duration_type_dots_staff_preserved':True,'two_fixed_source_bars':[15,16],'two_fixed_notes':[39,39],'each_independent_source_role_lengths':['4','4','4'],'strict_full_score':ev['strict'],'independent_per_bar_native':ev['native_per_bar'],'actual_whole_score_native':{k:v for k,v in ev['native_whole_document'].items()if k not in ['missing','extra']},'old_first_strict':[1029,1103],'old_first_per_bar_native':[1030,1103],'strict_increment':31,'per_bar_native_increment':31,'first_frozen_new_work_all4_pages_preserved':True,'post_reference_development_not_unseen_success':True,'volta_experiment_remains_not_integrated':True,'combined_experiment_whole_native':{k:v for k,v in combined['native_whole_document'].items()if k not in ['missing','extra']},'remaining_source_bars':['12','13','19','42','43','44','49'],'next_alternate_staff_probe':{'integrated':False,'one_unassigned_B2_has_unique_lower_staff_head_with_source_pitch_geometry':True,'probe_assumed_clefs_not_production_ready':True},'general_goal_complete':False,'full_expressions_accuracy_certified':False,'full_entrypoint':full}
(OUT/'final-verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');summary={'round':36,'date':'2026-11-12','general_goal_complete':False,'verification':result,'previous_summary':'evaluation-summary-round34.json','last_genuine_first_result':'round34/unseen-new-work/first-document-evaluation.json','report':'report-round36.html'}
for name in ['evaluation-summary.json','evaluation-summary-round36.json']:(ROOT/name).write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
table=''.join('<tr>'+''.join('<td>'+html.escape(str(x))+'</td>'for x in [r['source_label'],r['expected'],r['observed'],r['strict_matches'],r.get('native',{}).get('matches'),'通过'if r['strict_complete']and r.get('native',{}).get('complete')else'未全对'])+'</tr>'for r in ev['rows'])
report='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>跨谱表完整声部时序修复：两小节已验证</title><style>body{max-width:1100px;margin:36px auto;padding:0 24px;font:17px/1.7 system-ui;color:#20323f}aside{background:#fff2dc;border-left:5px solid #ae6a0a;padding:16px}.pass{background:#eaf6ee;padding:16px}table{border-collapse:collapse;width:100%}td,th{border:1px solid #d5dee6;padding:7px}img{max-width:100%}a{color:#165b9d}h1{font-size:30px}h2{font-size:23px}.muted{color:#536372}</style>
<h1>跨谱表分解和弦：用三条独立源图声部校正时序</h1><p class="muted">2026-11-12 · 第36轮 · 新可选步骤已接入并实际重跑完整四页</p>
<p class="pass">门德尔松Op.19 No.1第15、16小节的39音现为39/39，逐小节独立实响也全部一致。整首严格字段从1029增至1060/1103，完整小节41增至43/50；逐小节独立实响从1030增至1061/1103，完整小节42增至44/50。原始首次四页及失败分数保留。</p>
<aside><b>整首仍未通过。</b>当前输出1104音、参考1103；第12、13、19、42、43、44、49小节仍存在音符或谱表差异。整首实际时间戳比较为307匹配/1104输出/1382参考，原首次是321。局部修复改变后续累积时间，不能用局部提高宣称全曲播放改善或通用成功。</aside>
<h2>此次可复用机制</h2><p>模型将独立半音符和随后进入同一物理谱表的十六分音符放进同一声部，错误等待持音结束，把后续音延后1.5拍。新步骤从真实音头空洞、符干方向、两条完整符梁、增时点和休止符读取各自声部；不采纳模型给出的起音时间来建立新时间表。</p>
<p>快速分解和弦跨两行连续读取，右手慢声部及左手慢声部分别独立读出完整4拍。三者总长必须相等，所有慢声部的起音、持音后休止和后续音都要与快速声部的实际印刷列唯一对齐。原图中未分配的实际音头、模糊符梁、不能证实的休止或冲突列会拒绝整个小节。当前实现不改变音高、谱表、音符数、音符书写值或增时点。</p>
<img src="round36/source15.png" alt="实际第15小节：三条独立声部，包括被其他符干遮挡的低音休止"><img src="round36/source16.png" alt="实际第16小节：跨两行的十六分音符与独立半音符和附点半音符">
<p>两音短符梁间距不到两个谱间距，原完整组读取器主动拒绝。新步骤使用已有短符梁斜率对齐读取，要求两条独立连续厚线与两个真实符干，不降低旧算法门限。空心半音符必须有实际封闭空洞及独立裸符干；附点来自真实孤立点，不从模型时值填入。</p>
<p>部分低音休止与相邻音头/符干叠加。实验只屏蔽另有独立证据的音头/符干，仍要求至少70%模板墨迹可见、绝对匹配与类别间隔通过；普通未遮挡休止继续使用原来的完整连通分量分类。新读取使用通用SMuFL字体与变音、音头、旗形竞争类，不读取参考休止类型。</p>
<h2>完整入口、保护与限制</h2><table><tr><th>验证</th><th>结果</th></tr><tr><td>完整PDF入口</td><td>原四页重新推理；最终第一页与独立开发导出字节一致，其余三页字节保持</td></tr><tr><td>关闭可选步骤</td><td>实际重跑第一页，字节与首次候选保持</td></tr><tr><td>生产反证</td><td>16/16：擦除音头、符干、符梁、增时点、休止或全部边界；已有时值/音高/音数/休止变化拒绝；原表达保持、已正确序列字节幂等、过期源输入拒绝</td></tr><tr><td>33张旧源图实际推理</td><td>33/33零新proposal，因此不会对其运行导出事务；不认证旧页所有音符正确</td></tr><tr><td>内容保持</td><td>两处原有延音线/连线/其他音符表达保持，其余17个原始第一页小节事件列表保持。完整表情正确性不在此保证内</td></tr><tr><td>源码</td><td>新增 --source-alternating-clock 默认关闭；83项生产文件和144项完整栈冻结，函数与经过测试的实验版本一致</td></tr></table>
<p>反证曾发现“修改别处音高后被拒绝，但规范化顺手改变了其变音显示”的副作用。初始失败保留，现仅对接受的事务规范化，并将未修改小节按原内容保留；所有保护重新通过。另一个初始擦除用例只擦了反复双线中的一条，另一条本来仍可证明边界；修正测试为擦除全部边界笔画，没有因此降低算法门限。</p>
<h2>当前完整50小节结果</h2><table><tr><th>原谱小节</th><th>参考</th><th>输出</th><th>严格匹配</th><th>独立实响匹配</th><th>状态</th></tr>'''+table+'''</table>
<h2>仍未接入的两类实验</h2><p>第35轮源图第二结尾终点修复仍独立保存；与本轮时序组合后输出1383/参考1382，精确时间匹配267，整首仍失败，所以不以此替换正式结果。边界修复与音符时序修复必须分别报告。</p>
<p>第37轮仅做物理谱表候选诊断：末页未匹配的B2在同一印刷列有唯一可证的下谱表音头。当前旧分配器被模型的上谱表标记限制，不能找到它。该诊断暂用固定谱号检查，未构成可复用生产修复；下一步要读取真实谱号上下文、排除歧义并验证跨谱表身份与完整音符库存。</p>
<h2>结果文件</h2><p><a href="round36/full-entrypoint-assembled.musicxml">当前正式整首MusicXML（含已知剩余错误）</a> · <a href="round36/final-verification.json">最终核验</a> · <a href="round36/full-entrypoint-verification.json">实际完整入口验证</a> · <a href="round36/clock_only-evaluation.json">逐音/逐小节/整首评价</a> · <a href="round36/production-controls/results.json">16项生产保护</a> · <a href="round36/REPRODUCE.md">复跑</a> · <a href="round36/HANDOFF-FINAL.md">交接</a> · <a href="report-round34.html">真正首次整首失败</a></p>
<p class="muted">Noctave / hmscomp / PDMX，CC BY4.0；输入来源和评价取得时间保存在第34轮。旧《枫叶拉格》整首1581音时序与2736反复实响通过、12音谱表来源差异仍保持。原51/51和242/242仅是当时对应范围，不能支持通用全对。自由华彩继续不强设固定演奏时长。</p></html>'''
assert all((ROOT/p).exists()for p in re.findall(r'(?:href|src)="([^"]+)"',report)if not p.startswith(('http','#')))
for name in ['report.html','report-round36.html']:(ROOT/name).write_text(report,encoding='utf-8')
header='''## 当前检查点：第36轮跨谱表完整声部时序（2026-11-12）

通用目标未完成。新可选 `--source-alternating-clock` 默认关闭；源图快速分解和弦、上方慢声部、下方慢声部分别独立证明4拍、逐列对齐。门德尔松15/16小节39/39正确，整首严格1060/1103（43/50完整小节），逐小节实响1061/1103（44/50），比首次各增加31。音高、音数、时值类型/增时点、谱表和原表达保持；其余第一页17个原始小节事件保持。

实际完整四页重新推理，最终第一页与开发导出相同、其他三页字节保持；关闭流程重跑保持首次字节。16/16生产反证，33旧源图实际推理零proposal；83生产/144完整栈冻结。当前整首实响307匹配/1104输出/1382参考仍失败，不能把局部提高当全曲通过。第35轮反复边界实验未接入，组合后267精确匹配仍失败。第37轮仅物理谱表候选诊断，未接入。

首次四页及1029/1103严格、1030/1103逐小节、321/1382全曲实响全部保留。剩余12/13/19/42/43/44/49小节，原物理谱表分配器受模型staff槽限制、漏音/额外音及其他时序仍需源图证明。

[报告](report-round36.html)、[正式整首候选](round36/full-entrypoint-assembled.musicxml)、[核验](round36/final-verification.json)、[复跑](round36/REPRODUCE.md)、[交接](round36/HANDOFF-FINAL.md)。

以下保留历史，以本段为当前。

---

'''
p=ROOT/'README.md';text=p.read_text(encoding='utf-8');assert not text.startswith('## 当前检查点：第36轮');p.write_text(header+text,encoding='utf-8');print(json.dumps({k:v for k,v in result.items()if k in ['round','production_files','production_controls','old_actual_source_inference_pages','two_fixed_notes','strict_full_score','independent_per_bar_native','actual_whole_score_native','general_goal_complete']},indent=2))
