import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round58';sys.path.insert(0,str(ROOT/'experimental'))
from source_document_ties import sha
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'));normal=lambda p:ET.tostring(ET.parse(p).getroot());compact=lambda r:{k:v for k,v in r.items()if k not in ['missing','extra']}
actual=load(OUT/'schumann-actual-verification.json');mendel=load(OUT/'mendelssohn-cached-verification.json');assert not actual['cached_baseline']and actual['prefix_reinferred']and not actual['upstream_reused_pages']and actual['matches_independent_development_or_previous_checkpoint_xml']
assert actual['strict']['observed']==402 and actual['strict']['matches']==381 and actual['strict']['complete_bars']==16 and actual['actual_midi']['matches']==105 and actual['actual_midi']['observed']==504
assert mendel['strict']['full_equal']and mendel['strict']['matches']==1103 and mendel['actual_midi']['full_equal']and mendel['actual_midi']['matches']==1371
assert Path(mendel['candidate']).read_bytes()==(ROOT/'round57/cached-complete-mendelssohn/candidate.musicxml').read_bytes()
assert(OUT/'disabled-multirole-clock/candidate.musicxml').read_bytes()==(ROOT/'round57/actual-complete-schumann/candidate.musicxml').read_bytes()
f=load(OUT/'actual-complete-schumann/frozen-inputs.json');assert len(f)==231 and f==load(OUT/'stack-integrated-frozen.json')and all(sha(r['path'])==r['sha256']for r in f)
old=load(ROOT/'round45/stack-final-frozen.json');assert len(old)==186 and all(sha(r['path'])==r['sha256']for r in old)
first=load(ROOT/'round47/first-seal.json');assert sha(first['candidate'])==first['candidate_sha256']and all(sha(r['candidate'])==r['sha256']for r in first['pages'])
proto=load(OUT/'prototype-frozen-v18.json');assert len(proto)==8 and all(sha(r['path'])==r['sha256']and Path(r['path']).read_bytes()==(ROOT/'experimental'/Path(r['path']).name).read_bytes()for r in proto)
names=['mixed-controls-v2/results.json','fast-flag-controls-0-v2/results.json','fast-flag-controls-1-v2/results.json','fast-flag-equivalence-v2.json','lazy-numeral-equivalence-final.json','source-controls-0-v3/results.json','source-controls-1-v3/results.json','export-controls-0-v3/results.json','export-controls-1-v3/results.json','numeral-controls-0-v7/results.json','numeral-controls-1-v7/results.json','wrapper-controls/results.json']
names.append('actual-curve-numeral-controls/results.json')
controls={n:load(OUT/n)for n in names};assert all(r['all_passed']for r in controls.values())
prior=[load(OUT/f'prior-regression-{i}-v1/results.json')for i in [0,1]];assert sum(r['completed']for r in prior)==33 and all(r['completed']==r['total']and all(not row['proposals']and row['original_candidate_unchanged']for row in r['rows'])for r in prior)
assert all(not any(q.get('reason')=='possible_printed_numeral_requires_separate_proof'for q in load(p).get('review',[]))for i in [0,1]for p in (OUT/f'prior-regression-{i}-v1').glob('*.json')if p.name!='results.json')
render=load(OUT/'render-verification.json');assert render['all_passed']and normal(OUT/'page1-final-v3.musicxml')==normal(OUT/'actual-complete-schumann/final-pages/page-01.musicxml')
assert normal(OUT/'export-controls-0-v3/positive.musicxml')==normal(OUT/'page1-development-v3.musicxml')and normal(OUT/'export-controls-1-v3/positive.musicxml')==normal(OUT/'page1-development-v3.musicxml')
result={'round':58,'date':'2026-11-12','reusable_entrypoint':'run_source_supported.py','disable_new_pass':'--no-multirole-clock','experimental_whole_stack_entries':231,'main_production186_unchanged':True,'all_frozen_entries_unchanged_during_actual_run':True,'actual_complete_schumann_pdf_pages_reinferred':2,'actual_run_no_baseline_or_stage_cache':True,'schumann_strict_fields':actual['strict'],'schumann_actual_midi':compact(actual['actual_midi']),'schumann_candidate':actual['candidate'],'schumann_candidate_sha256':actual['candidate_sha256'],'source_multirole_changes':actual['source_multirole_changes'],'actual_matches_independent_development':True,'existing399_pitched_nodes_retained_three_actual_roles_added':True,'both_source_bars11_15_strict_complete':all(q['strict_complete']for q in actual['rows']if q['measure_index']in [11,15]),'actual_midi_regressed_one_match_not_playback_success':True,'mendelssohn_complete_cached_pages':4,'mendelssohn_strict_fields':mendel['strict'],'mendelssohn_actual_midi':compact(mendel['actual_midi']),'mendelssohn_exact_previous57_xml':True,'disabled_multirole_exact_previous57_xml':True,'controls':{k:{kk:vv for kk,vv in r.items()if kk in ['passed','total','executions','all_passed']}for k,r in controls.items()},'old33_cached_pages_no_new_multirole_proposals':True,'prior33_pages_never_reached_changed_numeral_veto':True,'render':render,'first_small2_and_opposite_side3_and_float32_7_failures_preserved':True,'original_first_predictions_preserved':True,'post_reference_development_not_new_blind_success':True,'whole_score_expression_layout_certified':False,'free_cadenza_fixed_performance_duration_claimed':False,'general_goal_complete':False,'known_remaining':['Actual whole MIDI105/479, worse than106/479; remaining malformed bar clocks and ties still cause drift','402 observed vs401 reference includes other extras and omissions; count is not accuracy','Finite independent font glyph tests do not certify exact overprinting on already owned glyphs','Expression placement, dynamics/tempo and full engraving unverified','New frozen complete-score blind generalization not established']}
clock=load(OUT/'actual-remaining-clock-diagnosis.json')
assert clock['candidate']['sha256']==actual['candidate_sha256']and clock['candidate_not_modified']and clock['reference_evaluation_only']
assert [r['measure']for r in clock['rows']if r['extent_delta']!='0']==[9,23]
assert next(r for r in clock['rows']if r['measure']==10)['first_nongrace_playback_delta']==1
assert next(r for r in clock['rows']if r['measure']==24)['first_nongrace_playback_delta']==1.5
result.update(remaining_clock_diagnostic=clock['rows'],test_provenance='round58/TEST-PROVENANCE.md')
ratio=load(OUT/'reference-ratio-audit.json')
assert ratio['fixed_raw_reference_scores_not_changed']and ratio['inference_not_changed']and ratio['isolated_renderer_ignores_this_unmarked_ratio_for_sounding_length']
result['reference_encoding_difference']=ratio
(OUT/'stack-final-frozen.json').write_text(json.dumps(f,indent=2));(OUT/'final-verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
summary={'round':58,'date':'2026-11-12','production_checkpoint':'round45/final-verification.json','reusable_development_entrypoint':'run_source_supported.py','last_genuine_frozen_first_test':'round47/final-verification.json','verification':result,'general_goal_complete':False,'report':'report-round58.html'}
for n in ['evaluation-summary.json','evaluation-summary-round58.json']:(ROOT/n).write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
header='''## 当前入口：合并符头、双符干与跨谱表节奏（第58轮，2026-11-12）

新增可关闭的 `--no-multirole-clock`：两个真实符头及各自符干、同一符头的上下符干、完整跨谱表符梁和真实符尾共同证明音值；两条完整主声部确定小节长度，其他声部可保留中途进入和空尾。不按参考凑拍，全部399个旧音符和表达保留，新增3个真实声部角色。

最终231项冻结文件从舒曼两页原始PDF重新识别：402个观察音符，严格381/401、完整16/25小节；此前366/401、14/25。实际MIDI105/479、候选504发音，较之前106/479下降1，不能称播放改善。第11、15小节严格字段匹配，但其他小节的全局偏移仍未解决。门德尔松4页缓存保持旧XML：1103/1103、50/50、实际MIDI1371/1371。关闭新步骤逐字节还原第57轮。

真实失败（小字号2、跨谱表另一侧3、浮点0.8被读为0.79999995）均保留并复测；形状尺寸按实际墨迹，数字与完整升号/曲线竞争，两侧检查及保守取整。数值和像素阈值没有按参考调节。原186项生产代码/模型/字体不变。当前仍为参考取得后的开发，未证明新谱盲测泛化，通用目标继续。

[第58轮报告](report-round58.html)、[实际整谱候选](round58/actual-complete-schumann/candidate.musicxml)、[核验](round58/final-verification.json)、[复跑](round58/REPRODUCE.md)、[交接](round58/HANDOFF-FINAL.md)。

---

'''
p=ROOT/'README.md';s=p.read_text(encoding='utf-8');assert not s.startswith('## 当前入口：合并符头');p.write_text(header+s,encoding='utf-8')
p=ROOT/'experimental/README.md';s=p.read_text(encoding='utf-8');s+='''

Round58 adds source_multirole_clock/export after grace/chord;
`--no-multirole-clock` restores round57 bytes. Actual mixed hollow/filled
body pairs and actual two-stem heads trigger complete physical role analysis.
Two complete first-column principal clocks anchor partial/cross-staff voices;
real empty prefixes/tails remain. Existing nodes/rests/expressions survive,
including current tie transfer guards and direction absolute positions.
Source long stems, whole physical rails, true flags and unique ownership are
mandatory. Both numeric sides of cross-staff rails are checked; finite
complete glyph competition and outward-rounded pixel support retain actual
small2/other-side3/float-boundary7 counterexamples as vetoes.

Final231-file actual Schumann PDF:402 observed notes,381/401 strict,16/25 bars;
actual MIDI105/479 with504events regresses one match and still fails. Both
changed bars are strict-complete; whole playback and other bars unresolved.
Mendelssohn4cached pages exactold:1103/1103,50/50,actualMIDI1371/1371.
Known reference-consumed development, not new blind success. Exact glyph
overprinting, full expression/dynamics/tempo and engraving unverified.
Original186 production entries and original first predictions unchanged.
''';p.write_text(s,encoding='utf-8')
report='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>跨谱表节奏：谱面改善，整曲播放仍失败</title><style>body{max-width:1060px;margin:40px auto;padding:0 22px;font:17px/1.75 system-ui;color:#20323f}aside{background:#fff0d6;border-left:5px solid #a66a00;padding:18px}table{border-collapse:collapse;width:100%;margin:22px 0}th,td{text-align:left;padding:12px;border-bottom:1px solid #ddd}figure{padding:18px;background:#f5f7fa}img{max-width:100%;height:auto}a{color:#09699c}</style><h1>跨谱表与双符干：局部谱面改善，整曲播放仍失败</h1><p>第58轮 · 2026-11-12 · 最终231项代码/模型/字体冻结</p><aside>原始舒曼两页PDF重新识别后，严格匹配从366/401升至381/401，完全匹配小节从14/25增至16/25；实际MIDI从106/479降至105/479。不能据局部修正宣称播放改善或通用51/51。已知作品均为取得参考后的开发，未证明新盲测泛化。</aside><table><tr><th>完整乐谱</th><th>舒曼：原PDF重跑2页</th><th>门德尔松：完整缓存4页</th></tr><tr><td>观察音符</td><td>402 / 参考401</td><td>1103 / 参考1103</td></tr><tr><td>严格匹配</td><td>381/401，之前366/401</td><td>1103/1103，旧XML逐字节保持</td></tr><tr><td>完全匹配小节</td><td>16/25，之前14/25</td><td>50/50</td></tr><tr><td>实际MIDI</td><td>105/479，候选504发音；之前106/479</td><td>1371/1371，候选1371发音</td></tr></table><h2>从原图恢复实际声部角色</h2><p>高的合并框含相邻空心和实心符头，宽的合并框则含同音高的实心和二分音符；分别证明两个完整符头及实际符干后才拆开。并排两个符干可同向，一个真实符头也可能连着上下两根符干；每个真实角色均保留。约17个谱间距的长符干必须测得实际端点和连续路径，再以整段符梁证明音值，不能因超过旧搜索上限漏掉。</p><p>真实符尾先于“裸四分符干”判定。完整符梁按实际线条、全部连接和局部线层共同验证，可跨谱表、跨符干方向；不按预测声部先分组。两条从首个原图列开始的完整主声部给出相同小节长度；其他声部由休止、同时列和实际音值进入，可中途结束，不虚构填充休止或裁短凑拍。所有399个旧音符保留，新增三个原图可证明的角色。力度、速度与旧连线/颤音表达的原图归属未认证。</p><figure><img src="round58/rendered-source-multirole-11.png" alt="第11小节实际导出"><figcaption>第11小节实际导出：19个音符角色，补回共享符头的下声部与独立二分音符，跨谱表声部保持一条逻辑声部。独立导入核对全部音高、谱表、声部、起点和时值。</figcaption></figure><figure><img src="round58/rendered-source-multirole-15.png" alt="第15小节实际导出"><figcaption>第15小节实际导出：18个音符，二分音符补回，跨谱表连接和真实空段保持。两个小节严格字段均匹配；全谱表达与排版仍未认证。</figcaption></figure><h2>保留真实失败，补上拒绝条件</h2><p>小字号斜体2粘在弧线上时，旧字体尺寸库漏掉它；扩充实际墨迹尺寸范围后重测。另一侧打印3最初被符干方向过滤忽略，跨谱表现检查两侧；完整升号必须在同一完整图形上胜过所有数字，注入3后不能继续冒充升号。真实7的支持率0.8曾被浮点算成0.79999995，最终向保守方向取整，边界触发停止。</p><p>数字模板必须处在实际符梁之外；仅由独立证明的符梁/符干、完整符头、实际升号、孤立1或完整渐细曲线解释的图形不能冒充独立数字。真实数字粘在曲线上仍要停止修改。规则覆盖有限字体、字号与位置，不能认证在已拥有图形上精确重叠打印的任意符号。没有推断连音比例。首次失败的原图、提议、日志及所有预测均保留。</p><p>导出会重读完整原图计划，保护全部旧音符、休止和表达，其他小节保持。完整源图反例、字体读法等价、数字注入、导出保护与入口验证均有独立记录。先前并行测试曾耗尽内存，失败/中断保留，后续降低整页并行度。源计划重读还发现了方向集合顺序不稳定和休止记录缺少列坐标，导出均先停止，修复后才继续。</p><h2>下一步仍须修整曲时钟</h2><p>其他错误小节仍导致后续播放整体偏移，所以本轮局部正确没有提高整曲MIDI。评估记录7个原匹配事件失去、6个新匹配事件得到，净少1；没有把这些事件擅称误撞。下一步须继续用原图证明剩余小节的符头、休止、附点、符尾/符梁与声部，不能直接按参考平移或裁短。402个观察音符大于参考401也不等于无漏音，仍有其他额外音和漏音。</p><p>关闭新步骤逐字节还原第57轮，门德尔松四页缓存保持旧结果。原186项生产代码、模型和字体及原始首次预测保持。通用无误识别、冻结后的全新完整谱盲测、表达速度与版面验证仍未完成。自由华彩不编造固定演奏时长或未印比例。</p><p><a href="round58/actual-complete-schumann/candidate.musicxml">实际整谱候选</a> · <a href="round58/final-verification.json">核验</a> · <a href="round58/REPRODUCE.md">复跑与边界</a> · <a href="report-round57.html">上一轮</a></p></html>'''
extra='<h2>参考编码与播放导入也要分别核对</h2><p>额外核查发现：第9个物理小节（原谱标8）主C5为可见空心符头，出版社MusicXML把它写为二分音符，却另含2:1的time-modification与一拍duration，没有对应的tuplet记谱节点。独立实际MIDI小例中，当前播放器对普通二分音符和这种未显示比例的写法生成相同持续音，说明不能直接把编码字段当作演奏时长。固定参考和所有既有评分保持；不能为追平参考而给原图未印的比例或华彩时长作补设。这项差异不能解释其余漏音、错音、错位与延音线问题。</p><p>整曲时钟诊断确认第9小节后首次发音整体晚1拍，第23小节后增加至1.5拍；XML的最远时值延伸与播放器的小节推进还不完全相同。诊断只读文件、没有平移或裁短候选。后续应按真实同时列、符头与声部重建，分别核验谱面忠实度和对现有参考的一致性。<a href="round58/reference-ratio-audit.json">参考比例与独立播放对照</a> · <a href="round58/actual-remaining-clock-diagnosis.json">实际输出时钟诊断</a> · <a href="round58/TEST-PROVENANCE.md">各批测试代码版本与边界</a></p>'
report=report.replace('</body>',extra+'</body>')if '</body>'in report else report.replace('</html>',extra+'</html>')
for n in ['report-round58.html','report.html']:(ROOT/n).write_text(report,encoding='utf-8')
print(json.dumps({'frozen_entries':231,'schumann_strict':actual['strict'],'schumann_actual_midi':compact(actual['actual_midi']),'general_goal_complete':False}))
