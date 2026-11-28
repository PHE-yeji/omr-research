import ast,hashlib,html,json,re,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round38';UN=ROOT/'round34/unseen-new-work';load=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();full=load(OUT/'full-entrypoint-verification.json');assert full['actual_complete_pdf_pages']==4 and full['all89_production_files_unchanged'];assert full['strict']['matches']==1079 and full['native_whole_document']['matches']==1355
frozen=load(OUT/'production-frozen.json');assert len(frozen)==89 and all(sha(r['path'])==r['sha256']for r in frozen)
sc=load(OUT/'production-shared-controls/results.json');vc=load(OUT/'production-volta-controls/results.json');pc=load(ROOT/'round37/production-controls/results.json');assert sc['all_passed']and sc['passed']==12 and vc['all_passed']and vc['passed']==10 and pc['all_passed']and pc['passed']==14
shared=[load(OUT/f'production-shared-regression-{i}/results.json')for i in [0,1]];volta=[load(OUT/f'production-volta-regression/results-{i}.json')for i in [0,1]];staff=[load(ROOT/f'round37/production-regression-{i}/results.json')for i in [0,1]]
for suite in [shared,volta,staff]:assert sum(r['completed']for r in suite)==33 and all(r['completed']==r['total']for r in suite)and all(not r['proposals']for shard in suite for r in shard['rows'])
matrix=load(ROOT/'round37/production-clef-controls/results.json');assert matrix['passed']==12 and matrix['total']==14 and all(not r['accepted']or r['actual']==r['expected']for r in matrix['rows'])
off=load(OUT/'disabled-verification.json');assert off['both_new_flags_disabled']and off['candidate_bytes_match_round37']and off['all89_hashes_unchanged'];oldoff=load(ROOT/'round37/disabled-verification.json');assert oldoff['candidate_bytes_unchanged']
content=load(OUT/'retained-content.json');assert content['all_current_note_expressions_ties_slurs_preserved']
seal=load(UN/'all-pages-first-inference-seal.json');assert all(sha(r['candidate'])==r['candidate_sha256']for r in seal['pages'])
for r in load(ROOT/'round37/production-frozen.json'):
    path=Path(r['path']);actual=OUT/'before-integration/run_free_cadenza.py'if path==ROOT/'run_free_cadenza.py'else path;assert sha(actual)==r['sha256']
for r in load(ROOT/'round36/stack-final-frozen.json'):
    path=Path(r['path']);actual=ROOT/'round37/before-integration/run_free_cadenza.py'if path==ROOT/'run_free_cadenza.py'else path;assert sha(actual)==r['sha256']
func=lambda p:{n.name:ast.dump(n,include_attributes=False)for n in ast.parse(Path(p).read_text(encoding='utf-8')).body if isinstance(n,ast.FunctionDef)}
modules=[(ROOT/'round37/source_clef_context.py','source_clef_context.py'),(ROOT/'round37/source_physical_staff.py','source_physical_staff.py'),(OUT/'source_flag_anchored.py','source_flag_anchored.py'),(OUT/'source_shared_clock.py','source_shared_clock.py'),(OUT/'export_shared_clock.py','source_shared_export.py'),(ROOT/'round35/source_volta_close.py','source_volta_close.py')]
assert all(func(source)==func(ROOT/'rhythm'/target)for source,target in modules)
for r in frozen:
    p=Path(r['path'])
    if p.suffix=='.py':
        target=OUT/'code-production'/p.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target)
stack={Path(r['path'])for r in load(ROOT/'round36/stack-final-frozen.json')}|{ROOT/'rhythm'/name for _,name in modules};assert len(stack)==150;(OUT/'stack-final-frozen.json').write_text(json.dumps([{'path':str(p),'sha256':sha(p)}for p in sorted(stack)],indent=2))
result={'round':38,'date':'2026-11-12','production_files':89,'final_full_stack_files':150,'new_optional_flags_since_round36':['--source-physical-staff','--source-shared-clock','--source-volta-close'],'all_default_false':True,'all4_actual_pdf_pages_reran':True,'actual_full_entrypoint_byte_matches_independent_development':True,'source49_staff_fix':True,'source44_one_staff_field_fixed_pitch_still_unresolved':True,'source12_shared_head_second_role_restored':True,'source12_strict_and_per_bar_native':[20,20],'source15_16_previous_repairs_retained':[39,39],'source49_50_complete_note_fields_and_native':[26,26],'missing_source_volta2_endpoint_after16_restored':True,'strict_full_score':full['strict'],'native_per_bar':full['native_per_bar'],'actual_whole_native':{k:v for k,v in full['native_whole_document'].items()if k not in ['missing','extra']},'sealed_first_whole_native':{'matches':321,'observed':1104,'expected':1382},'sealed_first_strict':[1029,1103],'first4sealed_candidates_unchanged':True,'post_reference_development_not_unseen_success':True,'production_source_controls':{'physical_staff':[14,14],'shared_role':[12,12],'source_volta':[10,10]},'clef_classification_matrix':{'exact_accepted':[12,14],'abstentions':2,'false_accepted':0},'actual_old33_sources_reinferred_for_each_new_stage':True,'all3_stages_zero_old_page_proposals':True,'new_shared_volta_disabled_actual_page1_bytes_unchanged':True,'physical_staff_disabled_actual_page4_bytes_unchanged':True,'current_note_expressions_preserved_under_changed_roles':True,'remaining_source_measures':[13,19,42,43,44],'full_score_pass':False,'full_expressions_layout_certified':False,'general_goal_complete':False,'candidate':str(OUT/'full-entrypoint-assembled.musicxml'),'candidate_sha256':sha(OUT/'full-entrypoint-assembled.musicxml')}
(OUT/'final-verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');summary={'round':38,'date':'2026-11-12','general_goal_complete':False,'verification':result,'previous_summary':'evaluation-summary-round36.json','last_genuine_first_test':'round34/unseen-new-work/first-document-evaluation.json','report':'report-round38.html'}
for name in ['evaluation-summary.json','evaluation-summary-round38.json']:(ROOT/name).write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
table=''.join('<tr>'+''.join('<td>'+html.escape(str(v))+'</td>'for v in [r['source_label'],r['expected'],r['observed'],r['strict_matches'],r.get('native',{}).get('matches'),'通过'if r['strict_complete']and r.get('native',{}).get('complete')else'未全对'])+'</tr>'for r in full['rows'])
report='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>共享音头与谱表修复：整首播放1355/1382</title><style>body{max-width:1100px;margin:36px auto;padding:0 24px;font:17px/1.7 system-ui;color:#20323f}aside{background:#fff2dc;border-left:5px solid #ae6a0a;padding:16px}.pass{background:#eaf6ee;padding:16px}table{border-collapse:collapse;width:100%}td,th{border:1px solid #d5dee6;padding:7px}img{max-width:100%}a{color:#165b9d}h1{font-size:30px}h2{font-size:23px}.muted{color:#536372}</style>
<h1>共享音头、物理谱表与反复结尾：整首实测继续提高</h1><p class="muted">2026-11-12 · 第37–38轮通用可选修复 · 实际重新推理原四页PDF</p>
<p class="pass">门德尔松Op.19 No.1目前严格字段1079/1103、输出1105音，45/50小节全对；独立逐小节实响1079/1103，45/50小节一致。包含反复的整首实际播放匹配1355/1382，输出1385个事件。相比真正首次严格1029、逐小节1030和整首321匹配，已修复多处可复用机制；首次文件及其失败成绩保持。</p>
<aside><b>仍未达到整首或通用无错。</b>第13、19、42、43、44小节仍未全对，存在额外音、错误音高及局部时序。1355/1382是音高、起音、时长三者同时匹配的播放事件，不代表只差27个漏音；错误时刻的同一音也会计为缺少一个正确事件并多出一个错误事件。输出总数比参考多3个，不能称无多余音。</aside>
<h2>新修复一：实际物理谱表，不受错误模型槽限制</h2><p>旧分配器只能在模型标记的谱表里寻找音头，末页B2因此无法对应到明显位于下谱表的实际音头。新步骤只处理原来没有一对一音头归属的音符，独立读取原图谱号的符号、所在行和八度变体，按音高格和实际书写值寻找唯一尚未占用的候选；另需同小节已归属音符与它共享完整双符梁、源图顺序和现有时序一致，才仅改变staff字段。</p>
<p>第49小节B2已正确归下谱表，末页26/26音符字段及实响全部通过。第44小节另有一音的实际上谱表低音谱号也被读取并修正了物理谱表；它的原模型升号仍未解决，未把该小节算通过。新步骤不改音高和时间，独立播放前后完全保持。</p>
<p>14/14生产反证通过。两字体14个谱号样例中12个明确识别，两个8度低音谱号因形状接近保留复核，未误判为普通低音谱号；没有降低阈值以求全通过。擦除实际谱号、音头、符梁、符干，或新增重复音头、改变候选音高/type/音符库存均拒绝相应修改。</p>
<h2>新修复二：双符干共享音头的两条实际音符角色</h2><img src="round38/source12-final-crop.png" alt="原谱第12小节：左下共享音头的相反符干、独立休止及快速伴奏"><p>第12小节同一个F♯3实际音头连接两根相反符干：一根属于独立四分音符，一根进入十六分音符的两条短符梁。模型只输出了四分音符角色，导致快声部少一个音并连带延迟后续。新步骤要求两根独立符干、两条真实短符梁和裸四分音符方向都被实际像素证明；才允许同一音头拥有两个角色。</p>
<p>快速声部、上方两个半音符和下方四分音符/两个休止/后续低音分别独立得到4拍，所有慢声部起点与快速音符列唯一一致。由此恢复的一条角色按同一实际音头复制音高，时间和值来自源图，未读取参考答案或按缺几个音来补数。第12小节现为20/20音符和实响。此前第15、16小节39/39的时序修复保持。</p>
<p>源旗形原先经归一化后难以区分旗数。新实验保留字体的实际物理大小及真实符干端点，对多个旗数共同匹配；不改变原有旗形分类器阈值。两条重复四分休止通过完整原始生成器来源标签和现有起音/声部身份绑定，未仅凭同类休止选择第一个。</p>
<p>12/12生产反证通过。擦除任一符干、共享音头、真实旗形或独立休止后不采纳；候选音高、type或额外音改变拒绝整个事务；已恢复角色再运行字节保持，过期源图拒绝。所有现有音符表达保持，其余18个原始第一页小节事件列表保持。</p>
<h2>新修复三：将源图可证的第二结尾终点接入可选流程</h2><p>此前单独实验的原图数字2、左钩、完整开放右端横线、跨两行的实际小节线端点、同一系统后续音乐及精确来源小节映射共同证明第16小节后的结束点。它只增加voltaDiscontinue，不改音符。10/10生产反证及33张旧源图零proposal通过。现在与第12小节时序一起接入，完整反复次数和时间戳可以一起评价。</p>
<p>新增/现有选项 --source-physical-staff、--source-shared-clock、--source-volta-close 均默认关闭；结尾修复要求 --xml-boundaries 提供明确的前后序号映射。所有识别规则不读参考XML、不按曲名或固定小节编号特判。当前成绩是看过参考后的开发修复，不能改称首次盲测成功。</p>
<h2>完整入口和旧谱保护</h2><table><tr><th>检查</th><th>结果及范围</th></tr><tr><td>正式完整入口</td><td>原四页PDF全部重新推理，89项生产代码/模型全程不变；四页最终文件与独立开发导出逐字节一致</td></tr><tr><td>关闭路径</td><td>新共享/结尾选项关闭时实际重跑第一页，与第37轮输出相同；此前物理谱表选项关闭时实际重跑末页，与第36轮输出相同</td></tr><tr><td>旧样本</td><td>三项新检测各自重读33张真实旧源图，均零proposal。没有候选变化，不等于33页所有音符正确</td></tr><tr><td>保护与源码</td><td>14+12+10项生产反证；89生产文件、150项完整栈及源码快照；新增函数与测试版本AST一致</td></tr><tr><td>历史保持</td><td>四页真正首次候选SHA保持，先前未过阈值和失败反证均保留；旧Op.53的51/51检查和242/242华彩仍只代表对应范围</td></tr></table>
<h2>50小节全部评价</h2><table><tr><th>原谱小节</th><th>参考</th><th>输出</th><th>严格匹配</th><th>独立实响匹配</th><th>状态</th></tr>'''+table+'''</table>
<h2>结果文件</h2><p><a href="round38/full-entrypoint-assembled.musicxml">当前整首MusicXML（仍含已知错误）</a> · <a href="round38/full-entrypoint-verification.json">逐音/逐小节/整首实际入口验证</a> · <a href="round38/final-verification.json">最终检查点</a> · <a href="round38/REPRODUCE.md">复跑</a> · <a href="round38/HANDOFF-FINAL.md">交接</a> · <a href="report-round36.html">上一正式检查点</a> · <a href="round34/unseen-new-work/first-document-evaluation.json">封存首次失败</a></p>
<aside>下一步处理剩余第13、19、42、43、44小节的源图库存和时序，随后还需冻结新版后测试另一首未参与开发的谱。全部表情、跨页表达和版面仍未认证；无固定比例的自由华彩继续不声明固定演奏时长。</aside><p class="muted">Noctave / hmscomp / PDMX，CC BY4.0；来源和评价取得时间在第34轮保存。旧《枫叶拉格》1581音时序与2736反复实响、12个谱表来源差异继续保留。以上是有明确范围的开发验证，通用目标仍在进行。</p></html>'''
assert all((ROOT/p).exists()for p in re.findall(r'(?:href|src)="([^"]+)"',report)if not p.startswith(('http','#')))
for name in ['report.html','report-round38.html']:(ROOT/name).write_text(report,encoding='utf-8')
header='''## 当前检查点：第38轮共享音头、物理谱表和第二结尾（2026-11-12）

通用目标未完成。三项默认关闭可选流程：`--source-physical-staff`、`--source-shared-clock`、`--source-volta-close`。89生产/150完整栈冻结；原四页PDF实际重推理并与开发导出字节一致。门德尔松现严格1079/1103、1105输出、45/50完整小节；逐小节实响1079/1103、45/50；含反复整首1355匹配/1385输出/1382参考，仍失败。

源图谱号与唯一未占用音头纠正两项物理staff；共享音头两根相反符干与三条独立完整4拍声部证明恢复第12小节一条遗漏角色，20/20；第15/16旧修复39/39保持；末页26/26字段/播放通过。源图第二结尾终点修复现已接入。三项14/12/10生产反证通过，各自重读33旧图均零proposal；谱号字库14例12明确/2保留复核、0错误接受。所有首测失败与SHA保留，非盲测满分宣称。

剩余第13/19/42/43/44小节：额外音、音高、时序仍待源图证据。首次严格1029、逐小节1030、整首321保留；全表达、版面和未来冻结新谱验证尚未完成。

[报告](report-round38.html)、[整首候选](round38/full-entrypoint-assembled.musicxml)、[核验](round38/final-verification.json)、[复跑](round38/REPRODUCE.md)、[交接](round38/HANDOFF-FINAL.md)。

以下保留历史，以本段为当前。

---

'''
p=ROOT/'README.md';old=p.read_text(encoding='utf-8');assert not old.startswith('## 当前检查点：第38轮');p.write_text(header+old,encoding='utf-8');print(json.dumps({k:v for k,v in result.items()if k in ['round','production_files','final_full_stack_files','strict_full_score','native_per_bar','actual_whole_native','remaining_source_measures','general_goal_complete']},indent=2))
