import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round57';sys.path.insert(0,str(ROOT/'experimental'))
from source_document_ties import sha
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'));compact=lambda r:{k:v for k,v in r.items()if k not in ['missing','extra']}
actual=load(OUT/'schumann-actual-verification.json');mendel=load(OUT/'mendelssohn-cached-verification.json')
assert not actual['cached_baseline']and actual['prefix_reinferred']and not actual['upstream_reused_pages']and actual['matches_independent_development_or_previous_checkpoint_xml']
assert actual['strict']['observed']==399 and actual['strict']['matches']==366 and actual['strict']['complete_bars']==14 and actual['actual_midi']['matches']==106 and actual['actual_midi']['observed']==501
assert mendel['strict']['full_equal']and mendel['strict']['matches']==1103 and mendel['actual_midi']['full_equal']and mendel['actual_midi']['matches']==1371 and mendel['matches_independent_development_or_previous_checkpoint_xml']
assert(Path(mendel['candidate']).read_bytes()==(ROOT/'round56/cached-complete-mendelssohn/candidate.musicxml').read_bytes())
assert(OUT/'disabled-grace-chord/candidate.musicxml').read_bytes()==(ROOT/'round56/actual-complete-schumann/candidate.musicxml').read_bytes()
frozen=load(OUT/'actual-complete-schumann/frozen-inputs.json');assert len(frozen)==223 and frozen==load(OUT/'stack-integrated-frozen.json')and all(sha(r['path'])==r['sha256']for r in frozen)
old=load(ROOT/'round45/stack-final-frozen.json');assert len(old)==186 and all(sha(r['path'])==r['sha256']for r in old)
first=load(ROOT/'round47/first-seal.json');assert sha(first['candidate'])==first['candidate_sha256']and all(sha(r['candidate'])==r['sha256']for r in first['pages'])
names=['source_nonhead_curve.py','source_body_inventory_v3.py','source_preserved_grace.py','source_structural_sign_exclusion.py','source_grace_chord_clock.py','source_grace_chord_export.py'];assert all((ROOT/'experimental'/n).read_bytes()==(OUT/n).read_bytes()for n in names)
control_names=[f'{kind}-{i}{version}/results.json'for kind,version in [('nonhead-controls','-v2'),('sign-controls','-v2'),('source-controls','-v2'),('export-controls','-v2')]for i in [0,1]]+['grace-controls/results.json','actual-head-controls.json','wrapper-controls/results.json']
controls={n:load(OUT/n)for n in control_names};assert all(r['all_passed']for r in controls.values())
prior=[load(OUT/f'prior-regression-{i}-v2/results.json')for i in [0,1]];assert sum(r['completed']for r in prior)==33 and all(r['completed']==r['total']and all(not row['proposals']and row['original_candidate_unchanged']for row in r['rows'])for r in prior)
render=load(OUT/'render-verification.json');assert render['all_passed'];normal=lambda p:ET.tostring(ET.parse(p).getroot());assert normal(OUT/'page1-final-v2.musicxml')==normal(OUT/'actual-complete-schumann/final-pages/page-01.musicxml');assert load(OUT/'pipeline-stage-verification.json')['all_passed']
result={'round':57,'date':'2026-11-12','reusable_entrypoint':'run_source_supported.py','disable_new_pass':'--no-grace-chord','experimental_whole_stack_entries':223,'main_production186_unchanged':True,'all_frozen_entries_unchanged_during_actual_run':True,'actual_complete_schumann_pdf_pages_reinferred':2,'actual_run_no_baseline_or_stage_cache':True,'schumann_strict_fields':actual['strict'],'schumann_actual_midi':compact(actual['actual_midi']),'schumann_candidate':actual['candidate'],'schumann_candidate_sha256':actual['candidate_sha256'],'source_grace_chord_changes':actual['source_grace_chord_changes'],'actual_matches_independent_development':True,'existing398_pitched_nodes_retained_one_actual_chord_tone_added':True,'existing_source_grace_node_content_and_clock_unchanged':True,'mendelssohn_complete_cached_pages':4,'mendelssohn_strict_fields':mendel['strict'],'mendelssohn_actual_midi':compact(mendel['actual_midi']),'mendelssohn_exact_previous56_xml':True,'disabled_grace_chord_exact_previous56_xml':True,'controls':{k:{kk:vv for kk,vv in r.items()if kk in ['passed','total','all_passed']}for k,r in controls.items()},'old33_cached_pages_no_new_grace_chord_proposals':True,'render':render,'failed_end_cut_and_current_grace_tie_experiments_preserved':True,'original_first_predictions_preserved':True,'post_reference_development_not_new_blind_success':True,'whole_score_expression_layout_certified':False,'free_cadenza_fixed_performance_duration_claimed':False,'general_goal_complete':False,'known_remaining':['Schumann still has wrong/missing/extra pitches, rhythms, graces and ties; actual MIDI106/479 fails','Malformed within-bar source clocks accumulate document playback drift; evaluation-only diagnosis retained','Source notehead/sign exclusion covers finite supported families, not arbitrary fonts','Expression/dynamics/tempo/engraving unverified','New frozen complete-score blind generalization not established']}
(OUT/'stack-final-frozen.json').write_text(json.dumps(frozen,indent=2));(OUT/'final-verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
summary={'round':57,'date':'2026-11-12','production_checkpoint':'round45/final-verification.json','reusable_development_entrypoint':'run_source_supported.py','last_genuine_frozen_first_test':'round47/final-verification.json','verification':result,'general_goal_complete':False,'report':'report-round57.html'}
for n in ['evaluation-summary.json','evaluation-summary-round57.json']:(ROOT/n).write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
header='''## 当前入口：保留倚音、排除弧线误检、补回共用符干和弦音（第57轮，2026-11-12）

新增可关闭的 `--no-grace-chord` 步骤：完整连续弧线及有限符头排除证明非音符；缩小符头与实际符尾证明既有倚音，原节点、位置和零符号时值保持；真实共用空心符干与完整原图库存证明漏掉的和弦音。全量源图计划重读，当前候选倚音含延音线时停止，未改原186项生产代码/模型/字体。

最终223项冻结文件从舒曼两页原始PDF重新识别：399个观察音符，严格366/401、完整14/25小节；实际MIDI106/479、候选501发音，仍失败。相比第56轮补回一个A3附点二分和弦音并修正一个F3错音，保留全部398旧音符和原倚音；MIDI匹配数没有增加。门德尔松四页缓存逐字节保持旧XML：1103/1103、50/50、实际MIDI1371/1371。

254次弧线反例、361检测框扫描、4项倚音、184次变音检查、16项原图、20次导出及13项入口检查通过；33张旧缓存页无新提议。真实失败（剪短弧端、当前候选倚音含延音线）均保留，修复后复跑。关闭新步骤逐字节还原第56轮。当前是参考取得后的开发，不是新盲测；通用51/51目标仍未完成，自由华彩不编造固定时长或未印比例。

[第57轮报告](report-round57.html)、[实际整谱候选](round57/actual-complete-schumann/candidate.musicxml)、[核验](round57/final-verification.json)、[复跑](round57/REPRODUCE.md)、[交接](round57/HANDOFF-FINAL.md)。

---

'''
p=ROOT/'README.md';s=p.read_text(encoding='utf-8');assert not s.startswith('## 当前入口：保留倚音');p.write_text(header+s,encoding='utf-8')
p=ROOT/'experimental/README.md';s=p.read_text(encoding='utf-8');s+='''

Round57 adds `source_grace_chord_clock.py`/export after body clock;
`--no-grace-chord` restores previous56 output exactly. Existing grace nodes
are retained only with source reduced head/actual flag/pitch and same-clock
principal proof. Initial/current ties, chord/time-modification conflicts refuse.
A complete thin curve with two tapering ends plus finite supported notehead
white-space exclusion can prove a nonhead. An actual missing hollow member
may join a positively measured common-stem chord with unique owned peer,
complete lanes and actual key/sign evidence. All old notes/rests/expressions
remain; source plan replay precedes export. Accidental exclusion includes
mandatory glyph subregions and independently proved long thin source strokes.

Final223-file actual complete Schumann PDF:399 observed notes,366/401 strict,
14/25 bars; actual MIDI106/479 with501events fails. One new sourceA3 chord
tone and one sourceF3 pitch correction; old398 nodes and grace unchanged.
Mendelssohn4cached pages exactold:1103/1103,50/50,actualMIDI1371/1371.
Known reference-consumed development, not fresh blind success. See round57
REPRODUCE and final-verification; original186 production entries unchanged.
''';p.write_text(s,encoding='utf-8')
report='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>倚音与漏和弦音：整曲仍待解决</title><style>body{max-width:1060px;margin:40px auto;padding:0 22px;font:17px/1.75 system-ui;color:#20323f}aside{background:#fff0d6;border-left:5px solid #a66a00;padding:18px}table{border-collapse:collapse;width:100%;margin:22px 0}th,td{text-align:left;padding:12px;border-bottom:1px solid #ddd}figure{padding:18px;background:#f5f7fa}img{max-width:100%;height:auto}a{color:#09699c}</style><h1>保留倚音、补回和弦音；整曲仍未全对</h1><p>第57轮 · 2026-11-12 · 最终223项代码/模型/字体冻结，原186项生产内容不变</p><aside>原始舒曼两页PDF已重新识别：补回一个实际低音和弦音，修正一个错音，既有倚音与398个旧音符保持。严格字段366/401，但实际MIDI仍只有106/479。当前不是通用51/51；已知作品是取得参考后的开发，不能称新盲测成功。</aside><table><tr><th>完整作品</th><th>舒曼2页：原PDF重新识别</th><th>门德尔松4页：完整缓存复跑</th></tr><tr><td>观察音符</td><td>399 / 参考401</td><td>1103 / 参考1103</td></tr><tr><td>严格字段匹配</td><td>366/401，之前364/401</td><td>1103/1103，旧XML逐字节保持</td></tr><tr><td>完全匹配小节</td><td>14/25，之前13/25</td><td>50/50</td></tr><tr><td>实际MIDI</td><td>106/479，候选501发音；匹配数未增加</td><td>1371/1371，候选1371发音</td></tr><tr><td>表达/速度/版面</td><td>未认证</td><td>未认证</td></tr></table><h2>一处弧线误检掩盖了真实漏音</h2><p>检测器把倚音上方的弧线顶端当作符头，完整库存因此停止修改。新增规则要求整条连续弧线、两个实际渐细端点、独立五线尺和有限支持的全/二分/实心符头像素排除共同成立，才把它视为非音符；不会按“细、扁、未分配”删除。两页361个检测框扫描中只排除该处，301个已确认符头未被排除。</p><p>该小节还有原有C4倚音。它只有在缩小实心符头、真实符尾与唯一后继主音证据齐全时才从普通拍长合计中单独保留；原节点、表达、谱表、声部、起点和零符号时值不变。低音A3附点二分音符则由真实空心符头、与C3完全相同的共用符干、附点、唯一完整声部及调号/变音证据补回。一个残余上谱表A3预测唯一对应实际F3，保留旧表达。</p><figure><img src="round57/rendered-source-grace-chord.png" alt="实际导出的倚音与补回和弦音"><figcaption>实际导出第18小节：原有倚音保持，低音附点二分和弦补齐。独立导入核对12音符含1个零符号时值倚音、4条完整4拍声部、保留休止，以及全部音高/谱表/声部/起点/时值。旧弧线和表达的源图正确性未据此认证。</figcaption></figure><h2>先保留真实失败，再修复</h2><p>初版把左端被剪去的弧线仍当作完整曲线，失败图和提议保持；最终要求两个端点都实际渐细。首次倚音保护只检查初始预测，未检查当前候选新加的延音线，反例显示仍会提议；最终同时检查两份节点，当前候选冲突即停止整小节修改。</p><p>变音检查受近水平长弧线干扰，初版仍停止；新增真实六谱间距长细笔画证据与必须子区域的白像素排除，没有放松阈值。升/降/还原/重升/重降符号跨两字体、三字号、三间距分别注入到两处源符头，180次注入均停止修改，另有4次原图正例通过。短或厚的变音符号不能作为长线掩去。</p><p>254次弧线/注入符头/端点/五线反例、361检测框扫描、4项倚音、184次变音、16项原图擦除/注入、20次导出保护和13项入口检查通过。33张旧缓存页无新提议。关闭新步骤逐字节还原第56轮输出；首次预测和全部失败保留。模块导入冲突曾令第一版开发导出正确停止，评估无提升，该失败输出也保留。</p><h2>播放问题仍需要继续</h2><p>严格字段提高没有提高整曲MIDI匹配。独立评估发现，其他错误小节有过长时值和错误起点，导致后续小节累计偏移；第10小节后约1拍、第16小节后约2拍、第24小节后约2.5拍。该信息仅用于评估定位，未按参考裁短任何时值。后续须依据原图完整符头、休止、附点、符梁/符尾和声部关系恢复时钟，不能为凑拍直接删音或缩时。</p><p>漏音、额外音符、音高、节奏、倚音及连线仍未全部解决。有限字体形状排除不是万能识别器；全谱表达归属、力度速度与排版未认证；冻结后的全新完整谱泛化尚未证明。自由华彩不编造固定演奏时长或未印比例，通用目标保持进行。</p><p><a href="round57/actual-complete-schumann/candidate.musicxml">实际整谱候选</a> · <a href="round57/final-verification.json">核验</a> · <a href="round57/REPRODUCE.md">复跑与边界</a> · <a href="report-round56.html">上一轮</a></p></html>'''
for n in ['report-round57.html','report.html']:(ROOT/n).write_text(report,encoding='utf-8')
print(json.dumps({'frozen_entries':223,'schumann_strict':actual['strict'],'schumann_actual_midi':compact(actual['actual_midi']),'mendelssohn_actual_midi':compact(mendel['actual_midi']),'general_goal_complete':False}))
