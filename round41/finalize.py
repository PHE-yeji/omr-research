import hashlib,html,json,re,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round41';load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'));sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();full=load(OUT/'full-entrypoint-verification.json');assert full['actual_complete_pdf_pages']==4 and full['all99_production_files_unchanged']and full['actual_output_matches_independent_development_xml'];off=load(OUT/'disabled-verification.json');assert off['new_flag_disabled']and off['candidate_bytes_match_round40']and off['all99_hashes_unchanged'];controls=load(OUT/'production-controls/results.json');assert controls['passed']==33 and controls['all_passed'];reg=[load(OUT/f'production-regression-{i}/results.json')for i in [0,1]];assert sum(r['completed']for r in reg)==33 and all(r['completed']==r['total']for r in reg)and all(not row['proposals']for r in reg for row in r['rows']);modules=['source_quantized_values.py','source_local_rest.py','source_quantized_clock.py','source_quantized_export.py'];assert all(sha(OUT/name)==sha(ROOT/'rhythm'/name)for name in modules);old=load(ROOT/'round40/stack-final-frozen.json');assert len(old)==156
for r in old:
    p=Path(r['path']);check=OUT/'before-integration/run_free_cadenza.py'if p==ROOT/'run_free_cadenza.py'else p;assert sha(check)==r['sha256']
frozen=load(OUT/'production-frozen.json');assert len(frozen)==99 and all(sha(r['path'])==r['sha256']for r in frozen);paths={Path(r['path'])for r in old}|{ROOT/'rhythm'/name for name in modules};assert len(paths)==160;(OUT/'stack-final-frozen.json').write_text(json.dumps([{'path':str(p),'sha256':sha(p)}for p in sorted(paths)],indent=2))
for r in frozen:
    p=Path(r['path'])
    if p.suffix=='.py':t=OUT/'code-production'/p.relative_to(ROOT);t.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,t)
seal=load(ROOT/'round34/unseen-new-work/all-pages-first-inference-seal.json');assert len(seal['pages'])==4 and all(sha(r['candidate'])==r['candidate_sha256']for r in seal['pages']);content=load(OUT/'export-audit.json');assert content['all_retained_pitch_expression_children_preserved'];p=load(OUT/'plan.json')['proposals'][0];q=next(r for r in p['source_rows']if r['value'].get('quantization_proof'));omitted=p['omitted_generator_rests'];assert len(omitted)==1 and omitted[0]['independently_blank_region']['accepted']
result={'round':41,'date':'2026-11-12','production_files':99,'final_full_stack_files':160,'flag':'--source-quantized-clock','default_enabled':False,'all4_original_pdf_pages_reran':True,'actual_output_matches_independent_development_xml':True,'source43_strict_and_native':[23,23],'new_fallback_only_half_pixel_stem_boundary':True,'actual_stem_pixels':q['value']['stem']['connected_length_pixels'],'old_minimum_pixels':q['value']['stem']['physical_minimum_pixels'],'invalid_note_generated_normal_rest_removed_only_with_source_absence':True,'removed_rest_was_not_marked_hidden':True,'pitched_note_inventory_and_pitch_staff_preserved':True,'all_retained_pitch_expression_children_preserved':True,'strict_full_score':full['strict'],'native_per_bar':full['native_per_bar'],'actual_whole_native':{k:v for k,v in full['native_whole_document'].items()if k not in ['missing','extra']},'controls':[33,33],'actual33_old_source_pages_zero_proposals':True,'new_flag_disabled_actual_page3_matches_round40_bytes':True,'first4_sealed_predictions_unchanged':True,'post_reference_development_not_unseen_success':True,'remaining_source_measures':[42,44],'full_score_pass':False,'full_expressions_layout_certified':False,'general_goal_complete':False,'candidate':full['candidate'],'candidate_sha256':full['candidate_sha256']};(OUT/'final-verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');summary={'round':41,'date':'2026-11-12','general_goal_complete':False,'verification':result,'previous_summary':'evaluation-summary-round40.json','last_genuine_first_test':'round34/unseen-new-work/first-document-evaluation.json','report':'report-round41.html'}
for name in ['evaluation-summary.json','evaluation-summary-round41.json']:(ROOT/name).write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
table=''.join('<tr>'+''.join('<td>'+html.escape(str(v))+'</td>'for v in [r['source_label'],r['expected'],r['observed'],r['strict_matches'],r.get('native',{}).get('matches'),'通过'if r['strict_complete']and r.get('native',{}).get('complete')else'未全对'])+'</tr>'for r in full['rows'])
report='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>像素边界和多余休止符：48/50小节通过</title><style>body{max-width:1100px;margin:36px auto;padding:0 24px;font:17px/1.7 system-ui;color:#20323f}aside{background:#fff2dc;border-left:5px solid #ae6a0a;padding:16px}.pass{background:#eaf6ee;padding:16px}table{border-collapse:collapse;width:100%}td,th{border:1px solid #d5dee6;padding:7px}img{max-width:100%}a{color:#165b9d}h1{font-size:30px}h2{font-size:23px}.muted{color:#536372}</style>
<h1>像素边界和多余休止符：门德尔松48/50小节通过</h1><p class="muted">2026-11-12 · 第41轮 · 原始四页PDF完整重新识别</p>
<p class="pass">第43小节现23/23音高、谱表、起音、时值和独立播放匹配。全曲严格1087匹配/1103输出/1103参考，48/50小节完整匹配；逐小节独立播放同样1087匹配。包含反复整首播放1363匹配/1382输出/1382参考。上轮47/50、1085匹配；本轮不增删任何有音高的音符，纠正两项时序/音值并移除一个原图不存在的生成休止符。</p>
<aside><b>仍未全曲或通用无错。</b>第42、44小节尚有错误；含反复整首仍有19个正确时间事件未匹配，同时19个错误/额外时间事件，不能直接解读为19个漏音。总数相等不代表内容正确。本轮是取得参考后的开发验证，未宣称另一首新谱盲测成功。</aside>
<h2>46像素被46.09像素的门槛挡住</h2><img src="round40/next-source43-short-stem.png" alt="原图真实低音四分音符与裸下符干"><p>原图低音G♯1的符干实际连通46像素，旧读取器要求超过46.093像素，因取整边界而放弃源图音值证明。新增读取只处理现有门槛落在半像素区间的情况，未整体降低门槛。仍需唯一实际符干、实心音头、零符梁、四种符尾级别与两套通用字体竞争，以及端点附近确实没有附着符尾。该低音原本预测正确，本轮补足的是原图证据，没有给它增添新音。</p>
<h2>普通休止符来自一个没有音高的音符预测</h2><p>模型另有一个<code>note_16 / pitch '_' </code>预测，拥有的导出器把它写成普通十六分休止符。它没有隐藏标记；先前进度里称“隐形”不准确，现已纠正。新规则不会只凭无音高就删休止符：附近的通用休止字形搜索必须没有候选，独立检查的一大片原图区域必须只剩已知谱线，而且三条完整声部必须在移除后各自独立得到同样4拍。实际休止符、不明墨迹、连线/延长号或显式属性都会阻止删除。</p>
<p>原谱真正的八分休止符位于谱表上方，改为局部通用字形读取，保留物理尺寸和类别竞争。快速16音、上方二分/八分/八分休止/四分声部、下方四个四分音符独立得到4拍，全部同时列吻合。由此纠正B3的起点1拍→3/4拍，以及末尾C♯4八分→四分。所有有音高的音符数量、音高和谱表保持，存续连线等内容保持。</p>
<h2>保护与复用验证</h2><p>33/33生产保护检查通过，包括两字体各四级符尾、擦除/缩短符干、擦除音头/符梁/符尾/真实休止符、在疑似多余休止符处加入真实休止符或不明墨迹、候选音高/音值/音数/休止修改、连线/延长号/显式属性、方向/谱号/拍号变化、保留表达、幂等、陈旧源图与结构校验。最初内容断言把正常缩进变化当成表达变化，失败记录保留；改为仅忽略无意义空白，实际连线内容仍逐项核对。</p>
<p>生产代码实际重读33张既有源图，零修改建议。这不表示这些旧候选全部正确。原四页重跑XML与独立受保护导出一致，其余三页字节保持；关闭新参数重处理第三页与第40轮字节一致。99生产文件、160项完整栈及源码快照冻结，四份真正首次预测仍封存。</p>
<p>新增可选参数<code>--source-quantized-clock</code>默认关闭；旧读取器保持。完整表达、版面和更多冻结后新谱验证尚未完成。原肖邦51个检查点和242个华彩音符仍只代表原范围；自由华彩不擅自声明固定演奏时长。</p>
<h2>50小节全部评价</h2><table><tr><th>原谱小节</th><th>参考音数</th><th>输出音数</th><th>严格匹配</th><th>独立播放匹配</th><th>状态</th></tr>'''+table+'''</table><h2>结果文件</h2><p><a href="round41/full-entrypoint-assembled.musicxml">当前整首MusicXML（仍含错误）</a> · <a href="round41/full-entrypoint-verification.json">实际完整流程核验</a> · <a href="round41/final-verification.json">检查点</a> · <a href="round41/REPRODUCE.md">复跑</a> · <a href="round41/HANDOFF-FINAL.md">交接</a> · <a href="report-round40.html">上轮报告</a></p><aside>继续处理第42小节两个真实角色共享音头和较短低音符干，以及第44小节音高/变音记号。第42小节45像素符干超出当前半像素范围，不能为得到通过结果随意扩大本规则。</aside></html>'''
assert all((ROOT/p).exists()for p in re.findall(r'(?:href|src)="([^"]+)"',report))
for name in ['report.html','report-round41.html']:(ROOT/name).write_text(report,encoding='utf-8')
header='''## 当前检查点：第41轮半像素符干边界和无音高预测生成休止符（2026-11-12）

通用目标未完成。新增默认关闭`--source-quantized-clock`，仅在原2.4谱间门槛的半像素区间读取真实唯一裸符干；保留真实休止字形、独立空白源图和三条完整4拍声部证明后移除一个无音高note预测生成的普通休止符。第43小节23/23；全曲严格1087匹配/1103输出/1103参考，48/50完整；含反复1363匹配/1382输出/1382参考，仍失败。

33/33生产保护、33真实旧图零proposal；99生产/160完整栈冻结；原始四页重跑与独立开发XML一致，其余三页字节保持，关闭新参数重处理第三页与第40轮字节一致。保留全部有音高音符数量/音高/谱表和存续表达内容。多余休止符没有隐藏标记，先前称“隐形”已更正。首测封存与初始失败保持，非盲测成功。

剩余42/44；42两个实际角色共用音头、另有45像素符干超出本规则范围，不随意放宽；44音高/变音仍待源图证明。全部表达、版面及冻结后新谱测试未完成。

[报告](report-round41.html)、[整首候选](round41/full-entrypoint-assembled.musicxml)、[核验](round41/final-verification.json)、[复跑](round41/REPRODUCE.md)、[交接](round41/HANDOFF-FINAL.md)。

以下保留历史，以本段为当前。

---

''';p=ROOT/'README.md';previous=p.read_text(encoding='utf-8')
if not previous.startswith('## 当前检查点：第41轮'):p.write_text(header+previous,encoding='utf-8')
print(json.dumps({k:result[k]for k in ['round','production_files','final_full_stack_files','strict_full_score','actual_whole_native','remaining_source_measures','general_goal_complete']},indent=2))
