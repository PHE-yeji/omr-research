import hashlib,html,json,re,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round42';load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'));sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();full=load(OUT/'full-entrypoint-verification.json');assert full['actual_complete_pdf_pages']==4 and full['all105_production_files_unchanged']and full['actual_output_matches_independent_development_xml'];off=load(OUT/'disabled-verification.json');assert off['new_flag_disabled']and off['candidate_bytes_match_round41']and off['all105_hashes_unchanged'];controls=load(OUT/'production-controls/results.json');assert controls['passed']==38 and controls['all_passed'];reg=[load(OUT/f'production-regression-{i}/results.json')for i in [0,1]];assert sum(r['completed']for r in reg)==33 and all(r['completed']==r['total']for r in reg)and all(not row['proposals']for r in reg for row in r['rows']);modules=['source_joined_values.py','source_typed_assignment.py','source_hollow_centres.py','source_temporal_notes.py','source_paired_clock.py','source_paired_export.py'];assert all(sha(OUT/name)==sha(ROOT/'rhythm'/name)for name in modules);old=load(ROOT/'round41/stack-final-frozen.json');assert len(old)==160
for r in old:
    p=Path(r['path']);check=OUT/'before-integration/run_free_cadenza.py'if p==ROOT/'run_free_cadenza.py'else p;assert sha(check)==r['sha256']
frozen=load(OUT/'production-frozen.json');assert len(frozen)==105 and all(sha(r['path'])==r['sha256']for r in frozen);paths={Path(r['path'])for r in old}|{ROOT/'rhythm'/name for name in modules};assert len(paths)==166;(OUT/'stack-final-frozen.json').write_text(json.dumps([{'path':str(p),'sha256':sha(p)}for p in sorted(paths)],indent=2))
for r in frozen:
    p=Path(r['path'])
    if p.suffix=='.py':t=OUT/'code-production'/p.relative_to(ROOT);t.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,t)
seal=load(ROOT/'round34/unseen-new-work/all-pages-first-inference-seal.json');assert len(seal['pages'])==4 and all(sha(r['candidate'])==r['candidate_sha256']for r in seal['pages']);content=load(OUT/'export-audit.json');assert content['all_retained_pitch_expression_children_preserved']and content['both_existing_shared_roles_retained'];p=load(OUT/'plan.json')['proposals'][0];assert len(p['source_rows'])==20 and len(p['source_rests'])==2 and not p['omitted_generator_rests'];result={'round':42,'date':'2026-11-12','production_files':105,'final_full_stack_files':166,'flag':'--source-paired-clock','default_enabled':False,'all4_original_pdf_pages_reran':True,'actual_output_matches_independent_development_xml':True,'source42_strict_and_native':[20,20],'two_real_existing_predictions_bound_to_two_actual_stem_roles':True,'no_pitched_notes_or_real_rests_added_or_deleted':True,'same_minimum_length_on_actual_joined_vertical_stroke':True,'hollow_body_refined_from_actual_complete_glyph':True,'clef_context_read_by_musical_time_not_XML_order':True,'actual_F_clef_at_two_beats_preserved':True,'all_retained_pitch_expression_children_preserved':True,'strict_full_score':full['strict'],'native_per_bar':full['native_per_bar'],'actual_whole_native':{k:v for k,v in full['native_whole_document'].items()if k not in ['missing','extra']},'controls':[38,38],'actual33_old_source_pages_zero_proposals':True,'new_flag_disabled_actual_page3_matches_round41_bytes':True,'first4_sealed_predictions_unchanged':True,'post_reference_development_not_unseen_success':True,'remaining_source_measures':[44],'full_score_pass':False,'full_expressions_layout_certified':False,'general_goal_complete':False,'candidate':full['candidate'],'candidate_sha256':full['candidate_sha256']};(OUT/'final-verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');summary={'round':42,'date':'2026-11-12','general_goal_complete':False,'verification':result,'previous_summary':'evaluation-summary-round41.json','last_genuine_first_test':'round34/unseen-new-work/first-document-evaluation.json','report':'report-round42.html'}
beam=load(OUT/'beam-export-diagnosis.json');assert not beam['beam_sequence_pass'];result.update(source42_beam_sequence_pass=False,known_beam_export_diagnosis='round42/beam-export-diagnosis.json');(OUT/'final-verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
for name in ['evaluation-summary.json','evaluation-summary-round42.json']:(ROOT/name).write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
table=''.join('<tr>'+''.join('<td>'+html.escape(str(v))+'</td>'for v in [r['source_label'],r['expected'],r['observed'],r['strict_matches'],r.get('native',{}).get('matches'),'通过'if r['strict_complete']and r.get('native',{}).get('complete')else'未全对'])+'</tr>'for r in full['rows'])
report='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>共享音头两个已有角色：49/50小节通过</title><style>body{max-width:1100px;margin:36px auto;padding:0 24px;font:17px/1.7 system-ui;color:#20323f}aside{background:#fff2dc;border-left:5px solid #ae6a0a;padding:16px}.pass{background:#eaf6ee;padding:16px}table{border-collapse:collapse;width:100%}td,th{border:1px solid #d5dee6;padding:7px}img{max-width:100%}a{color:#165b9d}h1{font-size:30px}h2{font-size:23px}.muted{color:#536372}</style>
<h1>共享音头两个已有角色：门德尔松49/50小节通过</h1><p class="muted">2026-11-12 · 第42轮 · 原始四页PDF完整重新识别</p>
<p class="pass">第42小节现20/20音高、谱表、起音、时值及独立播放匹配。整首严格1095匹配/1103输出/1103参考，49/50小节完整匹配；逐小节独立播放同样1095匹配。包含反复整首1371匹配/1382输出/1382参考。上轮48/50、1087匹配；本轮修复8项起点，不增删有音高音符或真实休止符。</p>
<aside><b>仍未全曲或通用无错。</b>当前测试谱第44小节尚未通过。谱面复核另发现第42小节两个三音组的符梁起始标记重复，分组显示需要修正；上述49/50只覆盖音高、谱表、起音、时值和独立播放，不代表全部记谱符号通过。整首播放有11个应有的时间事件未匹配并有11个错误/额外事件，不等于11个漏音。本轮是取得参考后的开发验证，仍需冻结后新谱验证。</aside>
<h2>一个真实音头承载两个已有角色</h2><img src="round40/source42-next.png" alt="源谱42小节，相反双符干、真实休止和中途谱号"><p>原图B2音头同时连接向上的十六分音符符干与向下的四分音符符干。模型已经输出了两个真实角色，旧分配器只能让一个预测拥有该音头。本轮按实际书写值分配两个物理角色，既不删除真实四分音符，也不再增加第三个音。快速跨谱表伴奏、上方两个二分音符与下方四分/休止声部分别独立得到4拍，所有同时列一致后才重排时序。</p>
<h2>读取完整符干和完整空心音头</h2><img src="round42/joined-stroke-source.png" alt="实际连接到音头的完整垂直墨迹"><p>低音B1从分割中心到末端只有45像素，但从真实音头接合位置到末端有51像素连续墨迹。新读法保持原2.4谱间的最小长度要求，不放宽半像素规则；还需唯一方向、实心音头、零符梁、两字体四级符尾竞争及端点附近无附着符尾。</p>
<p>另一个空心D♯4只检测到了9×10像素内部小区域。通用实际尺寸字形竞争重新找到23×20完整音头，类别差距明确；账线几何残差由0.313降至0.026，保留0.3门槛。没有按预期音高挪位置，也没有增加音头。</p>
<h2>谱号按音乐时间解释</h2><p>MusicXML可先写长音及2拍处低音谱号，再回退时间写前面的快速声部。简单按文件先后读谱号会错误地认为那些早期音符使用了新谱号。新局部读取按音乐时间验证上下文，按原图在2拍处保留F谱号，并按起音顺序导出；这不表示旧文件中的实际谱号时间原来一定有错。音高、存续连线和两个真实休止符均保留。</p>
<h2>保护和实际验证</h2><p>38/38生产保护检查通过，包括共享音头/两根符干、完整空心字形、中途谱号、重叠休止符和符梁擦除，空心填实、两字体各四级符尾、重复音头、候选音高/音值/音数/上下文修改、时间谱号、表达保留、幂等、陈旧源图和结构校验。生产代码另实际重读33张既有谱页，零修改建议；不表示这些旧候选全部正确。</p>
<p>四页实际重跑XML与独立受保护导出一致，其余三页字节保持。关闭新参数重跑第三页，与第41轮字节一致。105生产文件、166项完整栈和源码快照冻结，四份真正首次预测及失败记录保持。新增参数<code>--source-paired-clock</code>默认关闭。</p>
<h2>50小节全部评价</h2><table><tr><th>原谱小节</th><th>参考音数</th><th>输出音数</th><th>严格匹配</th><th>独立播放匹配</th><th>状态</th></tr>'''+table+'''</table><h2>结果文件</h2><p><a href="round42/full-entrypoint-assembled.musicxml">当前整首MusicXML（第44小节仍有错误）</a> · <a href="round42/full-entrypoint-verification.json">实际入口核验</a> · <a href="round42/final-verification.json">检查点</a> · <a href="round42/REPRODUCE.md">复跑</a> · <a href="round42/HANDOFF-FINAL.md">交接</a> · <a href="report-round41.html">上轮报告</a></p><aside>第44小节已发现约75%大小的实际高音谱号，独立试读可识别，但尚未接入和完成保护测试；还需完整混合音值与音高/变音证明。原肖邦51个检查点和242个华彩音符仍只覆盖原范围，自由华彩不擅自声明固定演奏时长。</aside></html>'''
assert all((ROOT/p).exists()for p in re.findall(r'(?:href|src)="([^"]+)"',report))
for name in ['report.html','report-round42.html']:(ROOT/name).write_text(report,encoding='utf-8')
header='''## 当前检查点：第42轮共享音头两个已有角色和时间谱号（2026-11-12）

通用目标未完成。默认关闭`--source-paired-clock`，两个真实已有音符按相反实际符干和书写值共同拥有音头；完整3条4拍声部证明时序。实际接合点到末端51像素完整符干保持原2.4最小长度；完整空心字形纠正内部小分割种子，音高门槛不放宽。第42小节20/20；全曲严格1095匹配/1103输出/1103参考，49/50完整；含反复1371匹配/1382输出/1382参考，仍失败。

38/38生产保护、33真实旧图零proposal；105生产/166完整栈冻结；原四页重跑与独立开发XML一致，其余三页字节保持；关闭新参数重跑第三页与第41轮一致。全部有音高音符、真实休止符及存续表达保留，谱号按音乐时间验证。首测封存和初始失败保持，非盲测成功。

当前谱第44小节仍未通过，约75%小谱号已独立试读但未接入；混合音值、音高和变音待源图证明。完整表达、版面、冻结后新谱测试仍未完成。

[报告](report-round42.html)、[整首候选](round42/full-entrypoint-assembled.musicxml)、[核验](round42/final-verification.json)、[复跑](round42/REPRODUCE.md)、[交接](round42/HANDOFF-FINAL.md)。

以下保留历史，以本段为当前。

---

''';p=ROOT/'README.md';previous=p.read_text(encoding='utf-8')
if not previous.startswith('## 当前检查点：第42轮'):p.write_text(header+previous,encoding='utf-8')
notice='当前第42小节符梁导出仍需修正，49/50仅指音符字段与独立播放范围。'
current=p.read_text(encoding='utf-8')
if notice not in current:p.write_text(current.replace('通用目标未完成。','通用目标未完成。'+notice,1),encoding='utf-8')
print(json.dumps({k:result[k]for k in ['round','production_files','final_full_stack_files','strict_full_score','actual_whole_native','remaining_source_measures','general_goal_complete']},indent=2))
