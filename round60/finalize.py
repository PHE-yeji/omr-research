import hashlib,json,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round60';load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'));sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();normal=lambda p:ET.tostring(ET.parse(p).getroot())
a=load(OUT/'schumann-actual-verification.json');b=load(OUT/'mendelssohn-cached-verification.json')
assert not a['cached_baseline']and a['prefix_reinferred']and not a['upstream_reused_pages']and a['matches_independent_development_or_previous_checkpoint_xml']
assert(a['strict']['observed'],a['strict']['matches'],a['strict']['complete_bars'])==(401,387,16)
assert(a['actual_midi']['observed'],a['actual_midi']['matches'])==(502,110)
changed_bar=next(r for r in a['rows']if r['measure_index']==9)
assert all(r['staff']=='1'for r in changed_bar['missing']+changed_bar['extra'])
assert b['strict']['full_equal']and b['actual_midi']['full_equal']and b['strict']['matches']==1103 and b['actual_midi']['matches']==1371
assert Path(b['candidate']).read_bytes()==(ROOT/'round59/cached-complete-mendelssohn-v2/candidate.musicxml').read_bytes()
assert(OUT/'disabled-ordinary-staff-clock/candidate.musicxml').read_bytes()==(ROOT/'round59/actual-complete-schumann-v2/candidate.musicxml').read_bytes()
freeze=load(OUT/'actual-complete-schumann/frozen-inputs.json');assert len(freeze)==249 and freeze==load(OUT/'stack-integrated-frozen.json')and all(sha(r['path'])==r['sha256']for r in freeze)
old=load(ROOT/'round45/stack-final-frozen.json');assert len(old)==186 and all(sha(r['path'])==r['sha256']for r in old)
first=load(ROOT/'round47/first-seal.json');assert sha(first['candidate'])==first['candidate_sha256']and all(sha(r['candidate'])==r['sha256']for r in first['pages'])
proto=load(OUT/'prototype-frozen-v2.json');assert len(proto)==14 and all(sha(r['path'])==r['sha256']and Path(r['path']).read_bytes()==(ROOT/'experimental'/Path(r['path']).name).read_bytes()for r in proto)
names=['ruler-controls-v1','attached-reader-controls-v2','structural-curve-controls-v1','sign-controls-v1','duplicate-role-controls','source-controls-0-v2','source-controls-1-v2','export-controls-0-v2','export-controls-1-v2','wrapper-controls'];controls={n:load(OUT/n/'results.json')for n in names};assert all(v['all_passed']for v in controls.values())
assert load(OUT/'owning-import-verification.json')['all_passed']
prior=[load(OUT/f'prior-regression-{i}-v1/results.json')for i in[0,1]];assert sum(r['completed']for r in prior)==33 and all(r['completed']==r['total']and all(not q['proposals']and q['original_candidate_unchanged']for q in r['rows'])for r in prior)
render=load(OUT/'render-verification.json');assert render['all_passed']and normal(OUT/'page1-final-v2.musicxml')==normal(OUT/'actual-complete-schumann/final-pages/page-01.musicxml')
clock=load(OUT/'actual-remaining-clock-diagnosis.json');assert clock['candidate']['sha256']==a['candidate_sha256']and clock['candidate_not_modified']
assert next(r for r in clock['rows']if r['measure']==10)['first_nongrace_playback_delta']==1
playback=load(OUT/'playback-change-audit.json');assert playback['lost_count']==0 and playback['gained_count']==3
compact=lambda v:{k:q for k,q in v.items()if k not in['missing','extra']}
result={'round':60,'date':'2026-11-12','reusable_entrypoint':'run_source_supported.py','disable_new_pass':'--no-ordinary-staff-clock','frozen_entries':249,'original186_production_model_font_entries_unchanged':True,'all_final_actual_run_frozen_inputs_unchanged':True,'all14new_modules_loaded_from_frozen_owning_directory':True,
        'actual_original_complete_schumann_pdf_pages_reinferred':2,'actual_no_baseline_or_stage_reuse':True,'schumann_strict':a['strict'],'schumann_actual_midi':compact(a['actual_midi']),'schumann_candidate':a['candidate'],'schumann_candidate_sha256':a['candidate_sha256'],'schumann_previous59':{'observed':402,'strict_matches':385,'complete_bars':16,'actual_midi_matches':107,'actual_midi_observed':504},
        'source_ordinary_staff_changes':a['source_ordinary_staff_changes'],'changed_bar_lower_staff_all_strict_fields_match':True,'all_original_predictions_and_failed_outputs_retained':True,'derived_candidate_removes_one_full_inventory_proved_duplicate':True,'one_source_full_size_ordinary_note_restored_from_false_grace':True,'true_reduced_grace_and_other_staff_old_timing_preserved':True,'mendelssohn_complete_cached_pages':4,'mendelssohn_strict':b['strict'],'mendelssohn_actual_midi':compact(b['actual_midi']),'mendelssohn_exact_round59_bytes':True,'disabled_pass_exact_round59_bytes':True,
        'controls':{k:{kk:vv for kk,vv in v.items()if kk in['all_passed','passed','total']}for k,v in controls.items()},'old33cached_pages_no_new_proposals_originals_unchanged':True,'render_serialized_fields_match_actual_output':render,'remaining_playback_clock_diagnostic':clock['rows'],'individual_actual_midi_change_audit':playback,
        'first_development_repeat_boundary_assembly_error_preserved':True,'first_wrong_actual_midi18of479_not_used_as_final':True,'full_source_expression_layout_ties_tempo_certified':False,'post_reference_development_not_new_blind_success':True,'free_cadenza_fixed_duration_or_unprinted_ratio_invented':False,'general_goal_complete':False,
        'known_remaining':['ActualMIDI110/479 still fails; upperstaff global+1quarter offset afterbar9 remains','401observed equals reference401but387strict only; count alone proves no omission guarantee','Other wrong chord pitches, genuine source tie/expression ownership and engraving remain unresolved','Exact glyph overprinting/arbitrary fonts or omitted tiny grace bodies not universally certified','New frozen whole-score blind generalization not established']}
(OUT/'stack-final-frozen.json').write_text(json.dumps(freeze,indent=2));(OUT/'final-verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
summary={'round':60,'date':'2026-11-12','production_checkpoint':'round45/final-verification.json','reusable_development_entrypoint':'run_source_supported.py','last_genuine_frozen_first_test':'round47/final-verification.json','verification':result,'general_goal_complete':False,'report':'report-round60.html'}
for n in['evaluation-summary.json','evaluation-summary-round60.json']:(ROOT/n).write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
header='''## 当前入口：谱线与真实连接的独立复核（第60轮，2026-11-12）

新开关 `--no-ordinary-staff-clock`。五条线逐条由其余四条预测，并要求两个原图观察域一致；符梁必须连接所有实际符干；原符尾读法已接受的证据保留，补充完整组件连接与跨真实谱线的实际路径。跨小节线曲线必须有完整渐细两端与唯一物理连接，粘连数字仍停止修改。

舒曼原两页PDF在最终249项冻结文件下重新识别：401个观察音符、严格387/401（此前385）、完整16/25小节；实际MIDI110/479（此前107）、502发音，仍失败。只修第9小节低音谱表：普通音误判装饰音得到恢复，按真实还原记号延续，并从完整源图证明后删除一个重复解码；原始预测保留，高音谱表旧时序与真实小装饰音不改。401个音不等于零漏音或全正确。

门德尔松四页缓存保持旧XML：1103/1103、50/50、实际MIDI1371/1371；33个其他缓存谱页无新提议，原候选不变。关闭新步骤逐字节还原第59轮。原186项生产代码/模型/字体与首次预测不变。首轮开发组装漏做反复记号规范化，18/479的错误评估与文件保留；补齐同一处理链后为110/479。已知作品为参考取得后的开发，通用目标与新谱盲测仍未完成。

[第60轮报告](report-round60.html)、[实际候选](round60/actual-complete-schumann/candidate.musicxml)、[核验](round60/final-verification.json)、[复跑](round60/REPRODUCE.md)、[交接](round60/HANDOFF-FINAL.md)。

---

'''
p=ROOT/'README.md';s=p.read_text(encoding='utf-8');assert not s.startswith('## 当前入口：谱线与真实连接');p.write_text(header+s,encoding='utf-8')
p=ROOT/'experimental/README.md';s=p.read_text(encoding='utf-8');s+='''

Round60 adds14source-only modules and ordinary_staff_clock/export after
dotted-note reflow. --no-ordinary-staff-clock restores round59bytes. Two
observation domains and leave-one-line-out ruler proof separate parallel
slurs; complete stem contacts compete before beam stack membership; old
accepted flags preserved with new full component ownership fallback. Full
tapered curves may cross a positively measured physical barline only with
unique complete halves. Independent sign centers cannot be peer noteheads;
exact overprinting unproved. Complete physical role/rest and vertical ink
inventories prove ordinary streams. Only an empty extra decoded node with
one actual single-stem owner may be suppressed, originals retained. A false
grace becomes ordinary only with normal body/value, independent clock and
actual carried-natural/sign-exclusion proofs. Otherstaff and truegrace,
rest/expression and absolute directions retained. Source replay mandatory.
Actual249file Schumann PDF:401observed,387/401strict,16/25bars,
actualMIDI110/479,502events. Whole playback still fails. Mendelssohn4cached
pages exactround59:1103/1103,50/50,actualMIDI1371/1371; old33cached pages
no new proposals. First development assembly omitted repeat convention and
produced18/479, preserved as failure; full chain and final actual yield110.
Original186entries and first predictions unchanged. Reference-consumed
development, not new blind success; no fixed cadenza time/unprinted ratio.
''';p.write_text(s,encoding='utf-8')
report='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>谱线与符干复核：整曲播放仍失败</title><style>body{max-width:1040px;margin:40px auto;padding:0 24px;font:17px/1.75 system-ui;color:#20323f}aside{background:#fff0d6;border-left:5px solid #a87300;padding:18px}table{width:100%;border-collapse:collapse;margin:22px 0}td,th{padding:12px;text-align:left;border-bottom:1px solid #ddd}figure{background:#f3f6fa;padding:18px}img{max-width:100%;height:auto}a{color:#09699c}</style><h1>谱线、符干与完整源图复核：局部改善，整曲仍失败</h1><p>第60轮 · 2026-11-12 · 最终249项输入冻结</p><aside>舒曼原两页PDF完整重跑：严格匹配从385/401升至387/401，实际MIDI从107/479升至110/479，完整小节仍16/25。观察音符数401恰好等于参考，也不能证明零漏音：仍有错音、漏音和额外音。已知作品是取得参考后的开发，不是新谱盲测成功。</aside><table><tr><th>完整作品</th><th>本轮结果</th><th>证据边界</th></tr><tr><td>舒曼2页</td><td>387/401严格；16/25小节；MIDI110/479</td><td>原PDF重新识别，无基线或阶段缓存</td></tr><tr><td>门德尔松4页</td><td>1103/1103；50/50；MIDI1371/1371</td><td>完整缓存回归，与第59轮XML相同</td></tr><tr><td>33个其他既有谱页</td><td>无新提议，原候选不变</td><td>缓存回归，不能据此认证旧结果正确</td></tr></table><h2>把连线与谱线分开证明</h2><p>近乎水平的连线会让旧的五线谱整体拟合产生两个解；每条线都改用其他四条线独立预测，并在两个原图范围取得一致证据。某处连线与谱线的长行支持相连，扩大观察域才分离出来，没有放宽粗细、间距或残差门槛。另一处连线与符梁近乎平行，新规则要求每一条符梁先与全部真实符干保持连续像素连接，才能计入符梁层数。</p><p>原有符尾读法已接受的结果保持。它拒绝时，补充规则只读取实际连到符干的完整符尾部分，并通过原始竖向墨迹跨过已测得的谱线遮罩连接组件。附近分离的指法或反复记号不混入符尾；字体层数竞争与原阈值保留。跨小节线的连线则需两侧完整组件、唯一真实小节线、渐细两端和全曲线拟合，不能用任意框解释数字。</p><figure><img src="round58/remaining-clock-source-bar9.png" alt="第9小节原始源图"><figcaption>原图：下谱表同时有合并的空心/实心符头、符梁、符尾、连线与还原记号；高音谱表另有真正的小装饰音。</figcaption></figure><figure><img src="round60/rendered-ordinary-staff-9.png" alt="实际导出第9小节"><figcaption>实际导出：只修低音谱表。恢复一个普通八分音符，保留已印还原记号的延续；删除一个由同一真实符头产生的空重复节点。全部17个导出音符及休止的音高、声部、谱表和时值经独立导入核验，高音谱表旧问题仍在。</figcaption></figure><h2>去重与恢复普通音需要完整源图证据</h2><p>每个真实符头、符干、符梁和休止必须有归属；还独立扫描竖向墨迹，新增未分割符干会阻止修改。声部从原图完整音值、实际同时列和连续符梁推导，不能按参考凑拍。只有一个实际符头和单一符干角色、两份解码音高/音值完全相同、唯一更好的位置归属以及两节点都没有受保护表达时，才允许从衍生候选去掉一个重复节点。原始预测始终保留。两个真实符干会保留两个角色。</p><p>误判装饰音的恢复需要正常大小实心符头、真实普通符干与符梁/符尾、唯一独立节奏，以及前一同音高的实际还原记号和新变音符号排除证明。真正的小装饰音保留原节点。其他谱表的旧音符、休止、时序、表达及绝对方向位置保持。原图重读计划和哈希必须一致，伪造证据、带表达的重复节点或受保护移动信息会拒绝导出。</p><h2>验证与保留的失败</h2><p>谱线28项、附着符尾/符梁81项、跨小节线曲线18项、变音符号31项，以及真实双符干角色对照均有记录。81项中的合成符尾测试要求不输出错误层数并保留旧读法的全部已接受结果；拒识不算正向识别成功。对粘在曲线上的数字、断开的符梁/符干、删除还原记号、新增未分割符干与伪造计划均测试停止。精确覆盖在已归属符号上的任意新符号、任意字体和遗漏的小装饰符仍未得到通用认证。</p><p>开发评估首轮遗漏了原流程的反复记号位置规范化，实际MIDI跌为18/479。错误组装、日志和输出完整保留；补齐同一处理链后为110/479，最终完整入口再从原PDF确认。字形缓存改用裁剪副本和有限条目，原图判断不变；没有沿用先前占用10GB以上内存的探测方式。最终249项冻结，原186项生产代码、模型、字体和首次预测保持。关闭新增步骤完整还原第59轮。</p><h2>离目标仍有距离</h2><p>387/401严格匹配和110/479实际MIDI仍失败；第9小节之后的高音谱表时钟问题仍导致全局偏移，没有为追平参考加入未印的2:1比例。401个观察音符不代表每一音都正确。其余和弦音高、源图延音线/表达归属、速度与排版、全新完整谱的冻结盲测泛化仍须继续。自由华彩不编造固定演奏时长。</p><p><a href="round60/actual-complete-schumann/candidate.musicxml">实际整谱候选</a> · <a href="round60/final-verification.json">最终核验</a> · <a href="round60/REPRODUCE.md">复跑与边界</a> · <a href="report-round59.html">上一轮</a></p></html>'''
report=report.replace('第9小节之后的高音谱表时钟问题仍导致全局偏移','逐事件核对保留原有107个MIDI匹配，新增3个；这不能替代完整谱面正确性验证。第9小节之后的高音谱表时钟问题仍导致全局偏移')
for n in['report-round60.html','report.html']:(ROOT/n).write_text(report,encoding='utf-8')
print(json.dumps({'frozen_entries':249,'schumann_strict':a['strict'],'schumann_actual_midi':compact(a['actual_midi']),'general_goal_complete':False}))
