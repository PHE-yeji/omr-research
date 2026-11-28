import hashlib,json,html
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round43';FINAL=OUT/'voice-final';load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'));sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
full=load(FINAL/'verification.json');render=load(FINAL/'render-verification.json');controls=load(FINAL/'controls/results.json');beams=load(FINAL/'beam-controls.json');assert controls['passed']==38 and beams['passed']==18 and controls['all_passed']and beams['all_passed'];assert render['notes_equal']and render['beam_groups_equal'];assert full['strict']['complete_bars']==49
production=load(FINAL/'production-frozen.json');assert len(production)==105 and all(sha(r['path'])==r['sha256']for r in production)
old=load(ROOT/'round42/stack-final-frozen.json');frozen=[{**r,'sha256':sha(r['path'])}for r in old];assert len(frozen)==166;changes=[r['path']for r,o in zip(frozen,old)if r['sha256']!=o['sha256']];assert changes==[str(ROOT/'rhythm/source_paired_export.py')];(FINAL/'stack-final-frozen.json').write_text(json.dumps(frozen,indent=2))
seal=load(ROOT/'round34/unseen-new-work/all-pages-first-inference-seal.json');assert len(seal['pages'])==4 and all(sha(r['candidate'])==r['candidate_sha256']for r in seal['pages'])
result={'round':43,'date':'2026-11-12','general_goal_complete':False,'production_files':105,'complete_stack_files':166,'changed_production_files':changes,'controls':{'paired_existing_protections':38,'beam_group_controls':18,'all_passed':True},'source42_beam_groups_match_source_in_XML_and_rendered_MEI':True,'source42_rendered_notes_time_staff_pitch_octave_match_XML':[20,20],'source42_twenty_notes_two_rests_and_expressions_preserved':True,'source42_actual_F_clef_at_2_beats_preserved':True,'earlier_chronological_beam_import_failure_retained':True,'render_layout_certified':False,'known_render_limitation':'First two paired figures have cross-staff stem placement different from source engraving; beam membership and clocks now verified. Full layout and expressions not certified.','strict_full_score':full['strict'],'native_per_bar':full['native_per_bar'],'actual_whole_native':{k:v for k,v in full['native_whole_document'].items()if k not in ['missing','extra']},'candidate':full['candidate'],'candidate_sha256':sha(full['candidate']),'final_entrypoint_scope':full['final_entrypoint_scope'],'prior_revision_actual_full_pdf_pages':4,'other_14_page3_measures_XML_unchanged':True,'first4_sealed_predictions_unchanged':True,'post_reference_development_not_unseen_success':True,'remaining_note_field_measure':[44],'source44_diagnostics':{'small_clef_prototype_controls':[33,33],'counterstem_partition_controls':[10,10],'actual_fast_rails_flags_complete':True,'actual_dot_erasure_rereads_undotted_eighth':True,'actual_slow_primary_beam_count':1,'secondary_hook_and_accidental_proofs_pending':True,'candidate_not_modified':True,'production_not_integrated':True},'full_score_pass':False}
(FINAL/'final-verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
summary={'round':43,'date':'2026-11-12','general_goal_complete':False,'verification':result,'previous_summary':'evaluation-summary-round42.json','last_genuine_first_test':'round34/unseen-new-work/first-document-evaluation.json','report':'report-round43.html'}
for name in ['evaluation-summary.json','evaluation-summary-round43.json']:(ROOT/name).write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
header='''## 当前检查点：第43轮连梁分组与声部连续导出（2026-11-12）

通用目标未完成。第42小节两个三音组重复起点已按源图连接图修复；随后发现交错声部导入会产生一条错误长梁，改为声部连续序列后，20个音符的显示转换时间、谱表、音名和八度及6组连梁成员均已核对。实际谱号仍位于2拍，20个音符、两个真实休止及表达保持。56项生产保护检查通过。当前图中前两个跨谱表图形的符干布局仍与原版不同，不宣称全部版式通过。

整首严格1095/1103，49/50小节完整；含反复1371/1382，仍失败。第44小节未改动：缩小谱号原型33/33、反向符干完整声部分割10/10，快声部源图连接完整、真实附点擦除反证及慢声部单条主梁已有证据，短梁钩和升降号仍待证明。

本轮先重跑四页原始PDF；声部连续导出的最终修订只复用了第三页原始预测、原图和分割缓存重跑实际入口，并与独立原型完全一致，其余三页沿用同轮实跑结果。首次四页预测保留，属于参考取得后的开发，不是新盲测成功。

[报告](report-round43.html)、[整首候选](round43/voice-final/assembled.musicxml)、[核验](round43/voice-final/final-verification.json)、[复跑与交接](round43/HANDOFF-FINAL.md)。

以下保留历史，以本段为当前。

---

'''
readme=ROOT/'README.md';s=readme.read_text(encoding='utf-8');assert not s.startswith('## 当前检查点：第43轮');readme.write_text(header+s,encoding='utf-8')
rows=''.join(f"<tr><td>{r['source_label']}</td><td>{r['expected']}</td><td>{r['strict_matches']}</td><td>{'字段匹配'if r['strict_complete']else'仍有错误'}</td></tr>"for r in full['rows'])
report='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>连梁分组已修复，整首仍49/50小节</title><style>body{max-width:1100px;margin:36px auto;padding:0 24px;font:17px/1.7 system-ui;color:#20323f}aside{background:#fff2dc;border-left:5px solid #ae6a0a;padding:16px}.pass{background:#eaf6ee;padding:16px}table{border-collapse:collapse;width:100%}td,th{border:1px solid #d5dee6;padding:7px}img{max-width:100%}a{color:#165b9d}h1{font-size:30px}h2{font-size:23px}</style>
<h1>连梁分组已修复，整首仍49/50小节</h1><p>2026-11-12 · 第43轮 · 尚未达到通用无错</p>
<p class="pass">第42小节的两个重叠连梁片段现在按实际连接关系形成三音组，中间音符不再被覆盖为起点。声部连续导出也消除了交错声部导入时出现的长梁。20个音符的显示转换时间、谱表、音名、八度与6个实际连梁组逐项一致，20个音符、两个真实休止、表达及2拍处换谱号保持。</p>
<aside>当前严格音符字段1095/1103，49/50小节；逐小节独立播放1095/1103；包含反复整首1371/1382，仍有11个时间事件未匹配和11个错误事件。第44小节仍未通过。显示图前两个跨谱表图形的符干布局与原版不同，全部表达、符号和版式尚未认证。后续改进属于取得参考后的开发，不能当成新的盲测成功。</aside>
<h2>源图与修复后的显示</h2><img src="round43/source42.png" alt="原谱42小节"><img src="round43/voice-final/rendered-final/page-01.png" alt="实际入口候选第三页，已按源图连梁组复查">
<h2>验证范围</h2><p>18项连梁保护与38项原有生产保护全部通过。按声部、谱表、符干方向和梁级合并有实际连接证据的片段；仅相邻的独立组不会合并。音符内容、两个真实休止、谱号时间和同页其余14小节均保持。</p><p>本轮第一修订重新识别完整四页原始PDF；最终声部连续修订复用第三页真实原图、首部预测和分割缓存，重跑实际入口并与独立原型逐字节一致，其他三页使用同轮四页实跑结果。105个生产文件和166项完整栈哈希已冻结，四页最初封存预测未改变。最终修订未重新运行四页模型推理。</p>
<h2>剩余第44小节</h2><img src="round44/source44.png" alt="第44小节原图，末尾慢声部附点八分及十六分音符"><p>缩小谱号原型33项检查通过；源图反向符干分割只有一组方向组合使三个声部各自完整得到4拍，10项分割保护通过。快声部连接/符尾覆盖完整；真实附点擦除后读取为无附点八分音符，慢声部单条连续主梁也已验证。短梁钩、错误音符归属和升降号尚待完整证明，尚未修改该小节候选，也未接入生产。</p>
<h2>逐小节音符字段</h2><table><tr><th>原谱小节</th><th>参考音符</th><th>严格匹配</th><th>状态</th></tr>'''+rows+'''</table><h2>文件</h2><p><a href="round43/voice-final/assembled.musicxml">当前整首MusicXML（第44小节仍有错误）</a> · <a href="round43/voice-final/final-verification.json">核验</a> · <a href="round43/voice-final/render-verification.json">显示转换核验</a> · <a href="round43/HANDOFF-FINAL.md">复跑与交接</a> · <a href="report-round42.html">上一轮</a></p><aside>原肖邦51个检查点与242个华彩音符仍只代表原有范围；自由华彩保留自由记谱，不虚构固定演奏时长。</aside></html>'''
for name in ['report-round43.html','report.html']:(ROOT/name).write_text(report,encoding='utf-8')
print(json.dumps({'round':43,'controls':56,'strict':result['strict_full_score'],'all166_hashes_verified':True,'first4_seals_unchanged':True,'general_goal_complete':False}))
