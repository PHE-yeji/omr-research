"""Close this checkpoint only after complete old-work and fresh-work evidence."""
import hashlib
import html
import json
import xml.etree.ElementTree as ET
from pathlib import Path

R=Path(__file__).resolve().parents[1];O=R/'round67';N=O/'unseen-op48no1';load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'));sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();normal=lambda p:ET.tostring(ET.parse(p).getroot())
assert not(O/'final-verification.json').exists()
a=load(O/'satie-actual-verification.json');s=load(O/'schumann-cached-verification.json');m=load(O/'mendelssohn-cached-verification.json');fresh=load(N/'first-whole-work-evaluation.json');seal=load(N/'first-seal.json')
assert a['strict']['full_equal']and a['actual_midi']['full_equal']and(a['strict']['matches'],a['strict']['complete_bars'],a['actual_midi']['matches'])==(289,47,455)
assert a['matches_development_or_previous66_xml']and not a['cached_baseline']and a['prefix_reinferred']and not a['upstream_reused_pages']
assert(s['strict']['matches'],s['actual_midi']['matches'])==(389,125)and s['matches_development_or_previous66_xml']
assert m['strict']['full_equal']and m['actual_midi']['full_equal']and m['matches_development_or_previous66_xml']
for name in ['cached-complete-schumann','cached-complete-mendelssohn']:assert(O/name/'candidate.musicxml').read_bytes()==(R/'round66'/name/'candidate.musicxml').read_bytes()
assert(O/'disabled-verified-tie-order/candidate.musicxml').read_bytes()==(R/'round66/actual-complete-satie/candidate.musicxml').read_bytes()
freeze=load(O/'stack-integrated-frozen.json');mapping=lambda f:{q['path']:q['sha256']for q in f};assert len(freeze)==273 and all(sha(q['path'])==q['sha256']for q in freeze)
for name in ['actual-complete-satie','cached-complete-schumann','cached-complete-mendelssohn','disabled-verified-tie-order']:assert mapping(freeze)==mapping(load(O/name/'frozen-inputs.json'))
assert mapping(freeze)==mapping(load(N/'first-inference/frozen-inputs.json'))==mapping(load(N/'frozen-before-acquisition.json'))
old=load(R/'round66/stack-final-frozen.json');assert sum(Path(q['path']).name!='run_source_supported.py'and sha(q['path'])==q['sha256']for q in old)==271
original=load(R/'round45/stack-final-frozen.json');assert len(original)==186 and all(sha(q['path'])==q['sha256']for q in original)
proto=load(O/'prototype-frozen.json');assert len(proto)==1 and all(sha(q['path'])==q['sha256']and Path(q['path']).read_bytes()==(R/'experimental'/Path(q['path']).name).read_bytes()for q in proto)
controls={name:load(O/name/'results.json')for name in ['tie-order-controls-v1','wrapper-controls']};assert controls['tie-order-controls-v1']['passed']==19 and all(q['all_passed']for q in controls.values())
prior=[load(O/f'prior-regression-{i}-v1/results.json')for i in [0,1]];assert sum(q['completed']for q in prior)==33 and all(q['completed']==q['total']and all(not r['proposals']and not r['changes']and r['source_unchanged']and r['candidate_exact_when_no_proposal']for r in q['rows'])for q in prior)
assert load(O/'owning-import-verification.json')['all_passed']and load(O/'second-importer-verification.json')['all_passed']
for path in [R/'round47/first-seal.json',R/'round61/new-work-satie/first-seal.json']:
 previous=load(path);assert sha(previous['candidate'])==previous['candidate_sha256']and all(sha(q['candidate'])==q['sha256']for q in previous['pages'])
assert normal(O/'satie-verified-order-v1/candidate.musicxml')==normal(O/'actual-complete-satie/candidate.musicxml')
order=load(O/'actual-complete-satie/verified-tie-order-audit.json');assert [q['ordinal']for q in order['changes']]==[46,51,100]and not order['withheld']
assert fresh['complete_pdf_pages']==6 and fresh['first_prediction_frozen_before_reference']and fresh['reference_downloaded_only_after_prediction_seal']and fresh['no_original_prediction_edited']
assert sha(seal['candidate'])==seal['candidate_sha256']and sha(seal['sealed_copy'])==seal['sealed_copy_sha256']and all(sha(q['candidate'])==q['sha256']and all(sha(i['path'])==i['sha256']for i in q['original_inputs'])for q in seal['pages'])
result={'round':67,'date':'2026-11-13','entrypoint':'run_source_supported.py','disable_new_behavior':'--no-verified-tie-order','frozen_entries':273,'all_owning_inputs_unchanged_during_complete_runs_and_new_first_test':True,'previous271_other_inputs_unchanged':True,'original186_production_model_font_entries_unchanged':True,'owning_tie_order_module_verified':True,'actual_original_satie_pdf_reinferred_pages':2,'satie_strict':a['strict'],'satie_actual_midi':a['actual_midi'],'satie_candidate':a['candidate'],'satie_candidate_sha256':a['candidate_sha256'],'actual_verified_tie_order_audit':order,'no_tie_or_written_duration_added_removed_or_inferred':True,'all_existing_pitches_clocks_and_expressions_preserved_by_new_pass':True,'new_matching_satie_actual_midi_events':6,'old_matching_satie_events_lost':0,'satie_already_reference_consumed_development_not_new_blind_success':True,'schumann_complete_cached_pages':2,'schumann_raw_midi_is_not_a_pure_note_error_rate':True,'schumann_strict':s['strict'],'schumann_actual_midi':s['actual_midi'],'schumann_exact_round66_bytes':True,'mendelssohn_complete_cached_pages':4,'mendelssohn_strict':m['strict'],'mendelssohn_actual_midi':m['actual_midi'],'mendelssohn_exact_round66_bytes':True,'disabled_new_behavior_exact_round66_bytes':True,'controls':{k:{kk:q[kk]for kk in ['all_passed','passed']}for k,q in controls.items()},'prior33cached_pages_no_new_proposals_originals_unchanged':True,'independent_music21_semantics_unchanged':True,'new_work':'Chopin Nocturne Op.48 No.1 full six-page edition','new_work_strict':fresh['strict'],'new_work_actual_midi':fresh['actual_midi'],'new_work_whole_work_success':fresh['whole_work_success'],'new_work_first_sealed_candidate':fresh['candidate'],'new_work_evaluation':'round67/unseen-op48no1/first-whole-work-evaluation.json','new_work_inference_completed_before_reference_download':True,'liebestraum_acquisition_excluded_from_new_blind_work_due_to_prior_used_pages':True,'all_first_predictions_and_failed_outputs_retained':True,'known_small_overprint_failure_still_unsupported_not_counted_as_pass':True,'free_cadenza_fixed_performance_duration_or_unprinted_ratio_invented':False,'general_goal_complete':False}
strict=fresh['strict'];midi=fresh['actual_midi'];outcome='全部匹配'if fresh['whole_work_success']else'未通过整曲全对';newtext=f"肖邦Op.48 No.1完整六页首次冻结测试：严格{strict['matches']}/{strict['expected']}（观察{strict['observed']}），完整{strict['complete_bars']}/{strict['reference_bars']}小节，实际MIDI{midi['matches']}/{midi['expected']}（观察{midi['observed']}），{outcome}。先完成并封存全部首次输出，再下载参考评分，推理未读取参考，首份文件保留。"
header='''## 当前实验入口：已有连续延音的编码顺序（第67轮，2026-11-13）

萨蒂原两页PDF在273项冻结输入下完整重新识别：严格289/289、47/47小节、实际MIDI455/455。新步骤只将3个已有连续延音音符的tie/tied顺序从start,stop规范为stop,start；须已有相邻同音高同声部的完整两端关系及明确线性时序，未添加延音、未改写音高或时值。独立music21解析证明原有延音含义不变。开关 `--no-verified-tie-order` 恢复第66轮字节。

'''+newtext+'''

舒曼完整缓存两页389/401、原始参考MIDI对照125/479；该对照也含倚音分配／导入差异，另行记录；门德尔松完整缓存四页1103/1103、MIDI1371/1371，均保持第66轮字节。萨蒂是已用参考的开发成功，不能代替新谱泛化。19项顺序控制、18项入口检查及33个既有缓存页回归通过。较小叠印、任意字体、源图表达排版和自由华彩全正确仍未认证，通用目标未完成。报告 `report-round67.html`，核验 `round67/final-verification.json`。

'''
table=''
for name,d,mm,scope in [('萨蒂2页',a['strict'],a['actual_midi'],'原PDF完整重新识别；开发材料'),('舒曼2页',s['strict'],s['actual_midi'],'完整缓存回归；仍失败'),('门德尔松4页',m['strict'],m['actual_midi'],'完整缓存回归'),('新谱肖邦Op.48 No.1六页',strict,midi,'冻结后首次全曲识别，封存后才读取参考')]:
 table+=f"<tr><td>{name}</td><td>{d['matches']}/{d['expected']} · {d['complete_bars']}/{d['reference_bars']}</td><td>{mm['matches']}/{mm['expected']}</td><td>{scope}</td></tr>"
report='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>萨蒂播放修复与新谱首次冻结测试</title><style>body{max-width:1040px;margin:36px auto;padding:0 24px;font:17px/1.75 system-ui;color:#20323f}aside{background:#fff0d6;border-left:5px solid #a87300;padding:18px}table{width:100%;border-collapse:collapse;margin:22px 0}td,th{padding:12px;text-align:left;border-bottom:1px solid #ddd}pre{overflow:auto;background:#f3f6fa;padding:16px}a{color:#09699c}</style><h1>萨蒂播放修复与新谱首次冻结测试</h1><p>第67轮 · 2026-11-13 · 273项代码／模型／字体输入冻结</p><aside>萨蒂原PDF完整重跑：严格289/289、47/47小节、实际MIDI455/455。此曲已用参考，属于开发成功。新谱是否全对须看独立首次测试；通用目标仍未完成。</aside><table><tr><th>完整作品</th><th>严格事件／完整小节</th><th>实际MIDI</th><th>证据范围</th></tr>'''+table+'''</table><h2>已有延音的顺序也会影响播放</h2><p>HOMR生成器把每个新延音标签插到duration后和notations前。在一个音符承接上一条延音、同时继续下一条时，新start会挤到已有stop前。MusicXML要求这类标签按音乐顺序stop,start排列。旧文件在测试的MIDI导出器中形成了自连的短延音；只调整3个已有续接节点的标签顺序，6个错误实际时长恢复匹配。</p><pre>原有连续音符：前一音 start → 当前音 [start, stop] → 后一音 stop
规范编码顺序：前一音 start → 当前音 [stop, start] → 后一音 stop</pre><p>新步骤不从参考推断延音，也不延长XML时值。先证明已有相邻同声部、同谱表、同书写音高的唯一两端关系、准确时序和双重声音／可见标记；反复、跳转、条件time-only、编号冲突、重复归属或缺端点均拒绝。反向还原记录的顺序必须得到完全相同的原XML树。独立music21解析在前后读出相同的原有延音含义。</p><h2>真正的新谱测试</h2><p>'''+html.escape(newtext)+'''</p><p>最初准备的《爱之梦》经目录核对发现部分页曾参与开发，已明确排除出新盲测；下载和分类记录保留。新谱采用肖邦Op.48 No.1的完整六页版，不改成简单节选，不先读取参考挑选错误，也不改参考音高或时值。</p><p>不论首次分数高低，首次模型预测、所有页级候选、整曲封存件及首次评价均保持。首次参考一经读取，此作品后续修改只能算开发，不能再次称为盲测。</p><h2>回归与限制</h2><p>19项顺序／反复／端点／MIDI最小控制和18项入口检查通过；33个既有缓存页无新提议，原文件保持。关闭本步骤精确恢复第66轮萨蒂。原186项生产代码／模型／字体和271项其他旧输入保持。舒曼仍未全对，较小叠印、任意字体、源图表达排版与自由华彩全正确仍不能保证。舒曼第9小节的原图主音写为二分音符，没有相应2:1；参考XML却将它压缩成一拍并改变了后续声部安排。原始分数保持，但不能把125/479单独解释为纯粹的识别错误率，也不能为了匹配它而加入未印出的连音比例。</p><p>自由华彩保留自由记谱，不编造固定演奏时长或未印出的连音比例。Satie和其他旧作品已用过参考的开发成功，不能据此声称任意谱51/51。</p><p><a href="round67/final-verification.json">最终核验</a> · <a href="round67/actual-complete-satie/candidate.musicxml">萨蒂完整MusicXML</a> · <a href="round67/actual-complete-satie/candidate.mid">萨蒂实际MIDI</a> · <a href="round67/unseen-op48no1/first-whole-work-evaluation.json">新谱首次评价</a> · <a href="round67/unseen-op48no1/sealed-first-assembled.musicxml">新谱封存输出</a> · <a href="round67/normalize_existing_ties.py">可复用延音顺序命令</a> · <a href="round67/LIMITATIONS.md">限制</a> · <a href="round67/upstream-findings.md">上游问题和标准依据</a> · <a href="round67/schumann-ornament-interpretation.md">舒曼倚音分配差异</a> · <a href="report-round66.html">上一轮</a></p></html>'''
for p in [R/'README.md',R/'experimental/README.md']:
 text=p.read_text(encoding='utf-8');assert not text.startswith('## 当前实验入口：已有连续延音');p.write_text(header+text,encoding='utf-8')
(O/'stack-final-frozen.json').write_text(json.dumps(freeze,indent=2));(O/'final-verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
summary={'round':67,'date':'2026-11-13','production_checkpoint':'round45/final-verification.json','reusable_development_entrypoint':'run_source_supported.py','last_genuine_frozen_first_test':'round67/unseen-op48no1/first-whole-work-evaluation.json','verification':result,'general_goal_complete':False,'report':'report-round67.html'}
for name in ['evaluation-summary.json','evaluation-summary-round67.json']:(R/name).write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
for name in ['report-round67.html','report.html']:(R/name).write_text(report,encoding='utf-8')
(O/'REPRODUCE.md').write_text(header+'''Workspace F:/workspace/omr-research/general-omr
Python F:/workspace/omr-research/.venv-comparison/Scripts/python.exe -X utf8
Whole PDF: run_source_supported.py --pdf <original.pdf> --out <new-empty-directory>
Disable only verified existing continuation encoding with --no-verified-tie-order.
Standalone: python round67/normalize_existing_ties.py --input score.musicxml --output new-score.musicxml
The standalone command uses only Python stdlib and source_verified_tie_order.py in the same directory. It does not recognize missing source ties.
Do not overwrite earlier outputs, rerun integrate.py/finalize.py, or reuse a consumed reference as a new blind test. New Op.48 No.1 first prediction was sealed before reference acquisition; its first score and files stay immutable. Original273 inputs frozen across all complete runs and first new-work test. General goal remains active.
''',encoding='utf-8')
print(json.dumps({'round':67,'satie_strict':a['strict'],'satie_actual_midi':a['actual_midi'],'new_work_strict':strict,'new_work_actual_midi':midi,'general_goal_complete':False},indent=2))
