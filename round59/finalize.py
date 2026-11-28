import hashlib,json,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round59';load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'));sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();normal=lambda p:ET.tostring(ET.parse(p).getroot())
a=load(OUT/'schumann-actual-verification.json');b=load(OUT/'mendelssohn-cached-verification.json')
assert not a['cached_baseline']and a['prefix_reinferred']and not a['upstream_reused_pages']and a['matches_independent_development_or_previous_checkpoint_xml']
assert a['strict']['observed']==402 and a['strict']['matches']==385 and a['strict']['complete_bars']==16
assert a['actual_midi']['observed']==504 and a['actual_midi']['matches']==107
assert b['strict']['full_equal']and b['actual_midi']['full_equal']and b['strict']['matches']==1103 and b['actual_midi']['matches']==1371
assert Path(b['candidate']).read_bytes()==(ROOT/'round58/cached-complete-mendelssohn/candidate.musicxml').read_bytes()
assert(OUT/'disabled-dotted-note-reflow/candidate.musicxml').read_bytes()==(ROOT/'round58/actual-complete-schumann/candidate.musicxml').read_bytes()
freeze=load(OUT/'actual-complete-schumann-v2/frozen-inputs.json');assert len(freeze)==235 and freeze==load(OUT/'stack-integrated-frozen.json')and all(sha(r['path'])==r['sha256']for r in freeze)
old=load(ROOT/'round45/stack-final-frozen.json');assert len(old)==186 and all(sha(r['path'])==r['sha256']for r in old)
first=load(ROOT/'round47/first-seal.json');assert sha(first['candidate'])==first['candidate_sha256']and all(sha(r['candidate'])==r['sha256']for r in first['pages'])
proto=load(OUT/'prototype-frozen-v3.json');assert len(proto)==4 and all(sha(r['path'])==r['sha256']and Path(r['path']).read_bytes()==(ROOT/'experimental'/Path(r['path']).name).read_bytes()for r in proto)
controls={name:load(OUT/name/'results.json')for name in ['dot-quarter-controls-v5','generic-dot-controls-v2','reflow-controls-0-v5','reflow-controls-1-v5','wrapper-controls']}
assert all(v['all_passed']for v in controls.values())and sum(controls[n]['passed']for n in ['reflow-controls-0-v5','reflow-controls-1-v5'])==21
assert load(OUT/'owning-import-verification.json')['all_passed']and load(OUT/'prior-owning-route-replay/results.json')['all_passed']
prior=[load(OUT/f'prior-regression-{i}-v2/results.json')for i in [0,1]];assert sum(r['completed']for r in prior)==33 and all(r['completed']==r['total']and all(not q['proposals']and q['original_candidate_unchanged']for q in r['rows'])for r in prior)
render=load(OUT/'render-verification.json');assert render['all_passed']and normal(OUT/'page2-development-v2.musicxml')==normal(OUT/'actual-complete-schumann-v2/final-pages/page-02.musicxml')
assert load(OUT/'cache-scope-equivalence.json')['all_passed']
clock=load(OUT/'actual-remaining-clock-diagnosis.json');assert clock['candidate']['sha256']==a['candidate_sha256']and clock['candidate_not_modified']
assert next(r for r in clock['rows']if r['measure']==24)['first_nongrace_playback_delta']==1
playback_change=load(OUT/'playback-change-audit.json');assert playback_change['lost_count']==1 and playback_change['gained_count']==3
compact=lambda v:{k:q for k,q in v.items()if k not in ['missing','extra']}
result={'round':59,'date':'2026-11-12','reusable_entrypoint':'run_source_supported.py','disable_new_pass':'--no-dotted-note-reflow','frozen_entries':235,'original186_production_model_font_entries_unchanged':True,'all_actual_run_frozen_inputs_unchanged':True,
        'actual_original_complete_schumann_pdf_pages_reinferred':2,'actual_no_baseline_or_stage_reuse':True,'schumann_strict':a['strict'],'schumann_actual_midi':compact(a['actual_midi']),'schumann_candidate':a['candidate'],'schumann_candidate_sha256':a['candidate_sha256'],
        'schumann_previous58':{'strict_matches':381,'complete_bars':16,'actual_midi_matches':105},'dotted_note_reflow_changes':a['source_dotted_note_reflow_changes'],
        'all402_old_pitched_nodes_retained_no_additions_or_deletions':True,'only_one_source_owned_standalone_dotted_quarter_written_value_changed':True,'other_voice_events_and_existing_gaps_durations_ratios_preserved':True,
        'mendelssohn_complete_cached_pages':4,'mendelssohn_strict':b['strict'],'mendelssohn_actual_midi':compact(b['actual_midi']),'mendelssohn_exact_round58_bytes':True,'disabled_pass_exact_round58_bytes':True,
        'controls':{k:{kk:vv for kk,vv in v.items()if kk in ['all_passed','passed','total']}for k,v in controls.items()},'old33_cached_pages_no_new_proposals_originals_unchanged':True,
        'raster_cache_scoping_preserves_exact_source_plan':True,'all_four_modules_import_from_frozen_owning_directory':True,'final33_owning_route_replay_exact_plans':True,'pre_import_fix_incomplete_runs_stopped_and_preserved':True,'final_source_primitive80percent_raster_abstains120percent_accepts':True,'failed_tests_and_original_predictions_preserved':True,
        'render_serialized_fields_match_actual_output':render,'remaining_playback_clock_diagnostic':clock['rows'],'individual_actual_midi_change_audit':playback_change,
        'fixed_reference_unprinted_ratio_not_copied':True,'full_lane_numeral_veto_not_bypassed':True,'other_beam_tuplet_meaning_not_certified':True,'whole_source_expression_layout_ties_tempo_certified':False,
        'post_reference_development_not_new_blind_success':True,'free_cadenza_fixed_duration_invented':False,'general_goal_complete':False,
        'known_remaining':['Actual MIDI107/479 still fails; global+1quarter playback offset afterbar9 remains','402 observed vs401 reference includes other extra/missing/wrong notes; count alone proves nothing','Physicalbar23 has other wrong chord pitches and is not strict-complete','Prior28pages first attempt stopped with real memory exhaustion; final33rerun after glyph cache scoping','80percent raster fails unchanged ruler gate; arbitrary fonts/damage/grace sizes unsupported','Complete fresh blind work generalization and full expression/tie/tempo/engraving correctness unproved']}
(OUT/'stack-final-frozen.json').write_text(json.dumps(freeze,indent=2));(OUT/'final-verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
summary={'round':59,'date':'2026-11-12','production_checkpoint':'round45/final-verification.json','reusable_development_entrypoint':'run_source_supported.py','last_genuine_frozen_first_test':'round47/final-verification.json','verification':result,'general_goal_complete':False,'report':'report-round59.html'}
for name in ['evaluation-summary.json','evaluation-summary-round59.json']:(ROOT/name).write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
header='''## 当前入口：附点归属与顺序声部修正（第59轮，2026-11-12）

新开关 `--no-dotted-note-reflow`。真实孤立附点进入旧符尾检查框时，仅排除该完整附点像素；保留原符头、符干、符尾竞争和粗细阈值。完整物理符干、唯一音高与顺序归属后，修正独立附点四分音符，保留其他音符原时值/比例与原有空隙，并保留其他声部、延音线、延长记号和表达。

最终235项冻结，舒曼原两页PDF从头重跑：385/401严格字段（此前381），完整16/25小节；实际MIDI107/479（此前105），候选504发音，仍失败。门德尔松完整四页缓存保持旧XML：1103/1103、50/50、实际MIDI1371/1371；关闭新步骤逐字节还原第58轮。402个旧音符完整保留。33个其他缓存谱页无新提议，原候选不变。完整声部的数字歧义仍会阻止改写，没有添加参考里的未印比例。

附点/符尾34项、通用字体/尺寸/上下符干24项、重排保护21项通过。此前缓存回归真实内存失败保留；释放每次原图重读的谱号/符尾字形缓存后33页完整重测，计划与释放前深比较一致。原186项生产代码/模型/字体与首次预测不变。已知作品为取得参考后的开发，未证明全新完整谱盲测，通用目标继续。

[第59轮报告](report-round59.html)、[实际候选](round59/actual-complete-schumann-v2/candidate.musicxml)、[核验](round59/final-verification.json)、[复跑](round59/REPRODUCE.md)、[交接](round59/HANDOFF-FINAL.md)。

---

'''
p=ROOT/'README.md';s=p.read_text(encoding='utf-8');assert not s.startswith('## 当前入口：附点归属');p.write_text(header+s,encoding='utf-8')
p=ROOT/'experimental/README.md';s=p.read_text(encoding='utf-8');s+='''

Round59 adds source_owned_dot_quarter, source_lane_stem_inventory,
source_dotted_note_reflow and source_dotted_note_export after multirole.
--no-dotted-note-reflow restores round58 bytes. A complete isolated source
augmentation dot alone is excluded from the existing hook thickness test;
head/flag/stem/stack evidence and thresholds unchanged. Wider dot ambiguity
check refuses a second dot cut at the legacy search edge. Only a source-owned
standalone dotted quarter's written value/duration changes, and subsequent
sequential onsets reflow with other old durations/gaps/ratios retained. No
reference target, bar fill, arbitrary tuplet ratio or pitch change. Existing
other voices, ties/expressions and absolute directions protected. Actual235
file wholePDF Schumann:385/401strict,16/25bars,actualMIDI107/479,504events;
still fails. Mendelssohn4cached pages exactround58:1103/1103,50/50,
actualMIDI1371/1371. Old33cached pages no new proposals. Original186entries
and frozenfirst predictions unchanged. Reference-consumed development,
not new blind success. Full notation/playback generality remains unproved.
''';p.write_text(s,encoding='utf-8')
report='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>附点识别修正：整曲仍未通过</title><style>body{max-width:1000px;margin:40px auto;padding:0 24px;font:17px/1.75 system-ui;color:#20323f}aside{background:#fff0d6;border-left:5px solid #ad7200;padding:18px}table{width:100%;border-collapse:collapse;margin:24px 0}td,th{text-align:left;border-bottom:1px solid #ddd;padding:12px}figure{background:#f3f6fa;padding:18px}img{max-width:100%;height:auto}a{color:#09699c}.pair{display:flex;gap:24px;align-items:flex-start;flex-wrap:wrap}.pair img{max-width:340px}</style><h1>附点被误当成符尾：已修正，整曲仍未通过</h1><p>第59轮 · 2026-11-12 · 最终235项输入冻结</p><aside>舒曼原始两页PDF重新识别：严格音符字段从381/401升至385/401，实际MIDI从105/479升至107/479，完整小节仍16/25。结果有改善，但未达到无漏音、无节奏错误。所有已知作品均为参考取得后的开发，不是新谱盲测成功。</aside><table><tr><th>完整作品</th><th>本轮结果</th><th>证据边界</th></tr><tr><td>舒曼《梦幻曲》2页</td><td>385/401严格；16/25小节；MIDI107/479</td><td>从原PDF重跑，无基线或阶段缓存</td></tr><tr><td>门德尔松4页</td><td>1103/1103严格；50/50小节；MIDI1371/1371</td><td>完整缓存回归，XML与上轮相同</td></tr><tr><td>33个其他既有谱页</td><td>无新提议，原候选不变</td><td>缓存回归，不能据此宣称原候选正确</td></tr></table><h2>原图可证明的一个通用错误</h2><p>短符干右侧的真实附点落入旧的符尾检查框，粗黑圆点使程序拒绝确认四分音符。新规则先独立确认完整实心符头、孤立附点、唯一符干、实际符尾竞争与零层符梁；只在最后的符尾粗细检查里排除该附点的真实像素。原始图不变、原阈值不变，不按模型音值或参考凑拍。第二个附点如果被旧搜索边缘截断，扩大后的歧义检查会停止修改。</p><div class="pair"><figure><img src="round59/fermata-stem-source.png" alt="原图实心附点四分音符"><figcaption>原图：实心符头、孤立附点、独立符干及延长记号。</figcaption></figure><figure><img src="round59/rendered-dotted-note-3.png" alt="实际导出第23小节"><figcaption>实际导出：修正附点四分音符。全部16个音符的音高、谱表、声部、起点与时值经过独立导入核对。其他音高、符梁排版与表达归属仍未全部认证。</figcaption></figure></div><h2>保留已存在的时间关系</h2><p>实际竖向符干扫描必须证明选中声部的物理成员完整，其他竖线需有反方向符头与符干证据；新增未归属符干会使修改停止。唯一音高、顺序和声部归属成立后，只改变独立附点四分音符本身的记谱时值，后面的起点按该变化顺延；其他音符原有时值、连音比例和空隙保持。其他声部不改，已有延音线、延长记号和表达保持，方向标记保留原绝对位置，没有新增或删除音符。</p><p>此前尝试完整重建声部，因实际数字3和曲线存在连音歧义而拒绝。这个拒绝条件没有为了通过而放宽；本轮不重新解释那些符梁的比例，也没有套用参考文件里未印出的2:1压缩或给华彩编造固定演奏时长。</p><h2>失败与验证均保留</h2><p>34项实际附点/符尾测试、24项通用字体尺寸和上下符干测试、21项原图与导出保护通过。真实符尾、切断符干、填空符头、额外附点、新增未归属符干、伪造计划、表达保护及重复运行均有记录。80%缩小图未通过原有五线谱定位门槛，保留拒绝；120%图通过。首次缩放测试预期写错的失败也保留，未据此放宽识别门槛。</p><p>第一次33页回归累计到28页后发生真实内存分配失败；相关日志和已完成记录保留。谱号/符尾字形缓存改为每次原图重读前后释放，完整计划与原版本深比较相同，之后33页全部重测。最终4模块与入口冻结后重跑实际PDF；原186项生产代码/模型/字体及原始首次预测不变。关闭新步骤逐字节还原第58轮。</p><h2>仍需解决的问题</h2><p>402个观察音符对参考401个，仍有漏音、额外音和错音。修正后第23小节的半拍额外偏移被去除，但第9小节之后仍整体晚1拍；整曲MIDI107/479远未通过。第23小节其他和弦音高错误仍在，完整小节数没有增加。完整表达、延音线源图归属、速度、排版和新完整谱盲测泛化仍未证明。</p><p><a href="round59/actual-complete-schumann-v2/candidate.musicxml">实际整谱候选</a> · <a href="round59/final-verification.json">最终核验</a> · <a href="round59/REPRODUCE.md">复跑与边界</a> · <a href="report-round58.html">上一轮</a></p></html>'''
report=report.replace('最终4模块与入口冻结后重跑实际PDF；','接入检查又发现我引入的路径问题：新模块仍优先搜索实验目录。两次未完成整谱运行已停止并保留；改为仅从冻结的所属目录导入，四模块路径独立核对通过，33页计划逐项重读相等，最终整谱重新运行。最终4模块与入口冻结后重跑实际PDF；')
report=report.replace('整曲MIDI107/479远未通过。','整曲MIDI107/479远未通过。逐事件对照记录1个原匹配失去、3个新匹配得到，净增2；不擅自把失去的匹配称为偶然碰巧，也不把新匹配直接当成完整谱面正确。')
for name in ['report-round59.html','report.html']:(ROOT/name).write_text(report,encoding='utf-8')
print(json.dumps({'frozen_entries':235,'schumann_strict':a['strict'],'schumann_actual_midi':compact(a['actual_midi']),'general_goal_complete':False}))
