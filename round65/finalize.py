"""Finalize this checkpoint only after actual whole runs and controls pass."""
import hashlib
import json
import xml.etree.ElementTree as ET
from pathlib import Path

R=Path(__file__).resolve().parents[1];O=R/'round65';load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'));sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();normal=lambda p:ET.tostring(ET.parse(p).getroot())
assert not(O/'final-verification.json').exists(),'One-time finalization already completed'
a=load(O/'satie-actual-verification.json');s=load(O/'schumann-cached-verification.json');m=load(O/'mendelssohn-cached-verification.json');e=load(O/'development-evaluation-v3.json')
assert(a['strict']['matches'],a['strict']['observed'],a['strict']['complete_bars'])==(288,289,46)
assert(a['actual_midi']['matches'],a['actual_midi']['observed'])==(448,455)
assert a['matches_development_or_previous64_xml']and not a['cached_baseline']and a['prefix_reinferred']and not a['upstream_reused_pages']
assert(s['strict']['matches'],s['actual_midi']['matches'])==(389,125)and s['matches_development_or_previous64_xml']
assert m['strict']['full_equal']and m['actual_midi']['full_equal']and m['matches_development_or_previous64_xml']
for name in ['cached-complete-schumann','cached-complete-mendelssohn']:assert(O/name/'candidate.musicxml').read_bytes()==(R/'round64'/name/'candidate.musicxml').read_bytes()
assert(O/'disabled-source-symbol-ownership/candidate.musicxml').read_bytes()==(R/'round64/actual-complete-satie/candidate.musicxml').read_bytes()
freeze=load(O/'stack-integrated-frozen.json');mapping=lambda f:{q['path']:q['sha256']for q in f}
assert len(freeze)==266 and all(sha(q['path'])==q['sha256']for q in freeze)
for name in ['actual-complete-satie','cached-complete-schumann','cached-complete-mendelssohn','disabled-source-symbol-ownership']:assert mapping(freeze)==mapping(load(O/name/'frozen-inputs.json'))
old=load(R/'round64/stack-final-frozen.json');assert sum(Path(q['path']).name!='run_source_supported.py'and sha(q['path'])==q['sha256']for q in old)==260
original=load(R/'round45/stack-final-frozen.json');assert len(original)==186 and all(sha(q['path'])==q['sha256']for q in original)
proto=load(O/'prototype-frozen.json');assert len(proto)==5 and all(sha(q['path'])==q['sha256']and Path(q['path']).read_bytes()==(R/'experimental'/Path(q['path']).name).read_bytes()for q in proto)
controls={name:load(O/name/'results.json')for name in ['domain-controls-v2','pitch-export-controls-v2','sign-source-controls-v1','wrapper-controls']};assert all(q['all_passed']for q in controls.values())
prior=[load(O/f'prior-regression-{i}-v1/results.json')for i in [0,1]];assert sum(q['completed']for q in prior)==33 and all(q['completed']==q['total']and all(not r['proposals']and r['original_candidate_unchanged']for r in q['rows'])for q in prior)
assert load(O/'owning-import-verification.json')['all_passed']and load(O/'render-verification.json')['all_passed']
assert(e['actual_midi']['old_matching_events_lost'],e['actual_midi']['new_matching_events_gained'])==(0,1)
for path in [R/'round47/first-seal.json',R/'round61/new-work-satie/first-seal.json']:
 seal=load(path);assert sha(seal['candidate'])==seal['candidate_sha256']and all(sha(q['candidate'])==q['sha256']for q in seal['pages'])
assert normal(O/'assembled-development-v3/candidate.musicxml')==normal(O/'actual-complete-satie/candidate.musicxml')
page=load(O/'actual-complete-satie/page-02/symbol-owned-chord-audit.json');assert len(page['changes'])==1 and not page['withheld']and not page['removed_proved_duplicate_ordinals']and page['added_pitched_notes']==0
change=page['changes'][0];assert change['measure']==3 and change['pitch_changes']==[{'ordinal':17,'old':['C',0,4],'new':['D',0,4]}]and not change['clock_changes']
remaining=[q['measure_index']for q in a['rows']if not q['strict_complete']];assert remaining==[46]
result={'round':65,'date':'2026-11-13','entrypoint':'run_source_supported.py','disable_new_behavior':'--no-source-symbol-ownership','frozen_entries':266,'all_owning_inputs_unchanged_during_complete_runs':True,'previous260_other_inputs_unchanged':True,'original186_production_model_font_entries_unchanged':True,'all5new_modules_loaded_from_owning_directory':True,'actual_original_satie_pdf_reinferred_pages':2,'satie_strict':a['strict'],'satie_actual_midi':a['actual_midi'],'satie_candidate':a['candidate'],'satie_candidate_sha256':a['candidate_sha256'],'previous64':{'strict_matches':287,'complete_bars':45,'actual_midi_matches':447,'actual_midi_observed':455},'first_satie_score_preserved':{'strict_matches':284,'expected':289,'observed':290,'complete_bars':42,'actual_midi_matches':224,'actual_midi_expected':455,'actual_midi_observed':283},'source_symbol_owned_chord_changes':a['source_symbol_owned_chord_changes'],'actual_second_page_audit':page,'all_existing_onsets_durations_staff_and_voices_preserved_by_new_change':True,'all_retained_note_expressions_rest_content_and_floating_positions_preserved':True,'old_matching_midi_events_lost':0,'new_matching_midi_events_gained':1,'schumann_complete_cached_pages':2,'schumann_strict':s['strict'],'schumann_actual_midi':s['actual_midi'],'schumann_exact_round64_bytes':True,'mendelssohn_complete_cached_pages':4,'mendelssohn_strict':m['strict'],'mendelssohn_actual_midi':m['actual_midi'],'mendelssohn_exact_round64_bytes':True,'disabled_new_behavior_exact_round64_bytes':True,'controls':{k:{kk:q[kk]for kk in ['all_passed','passed']}for k,q in controls.items()},'prior33cached_pages_no_new_proposals_originals_unchanged':True,'render_verification':load(O/'render-verification.json'),'known_remaining_failure_bars':remaining,'all_first_predictions_and_failed_outputs_retained':True,'undersized_filled_overprint_failure_still_unsupported_not_counted_as_pass':True,'exact_overprinting_on_owned_accidental_symbol_not_certified':True,'chord_dot_matching_research_not_integrated':True,'reference_consumed_development_not_new_blind_success':True,'free_cadenza_fixed_performance_duration_or_unprinted_ratio_invented':False,'general_goal_complete':False}
header='''## 当前实验入口：符号归属与残余错音修复（第65轮，2026-11-13）

萨蒂原两页PDF在266项冻结输入下完整重新识别：严格288/289（观察289）、46/47完整小节、实际MIDI448/455（观察455）。比第64轮新增1个发音匹配、旧匹配丢失0。第47小节一个C4经完整源图证明改为D4；所有原有起点、时值、谱表、声部、表达和休止保持。第46小节仍错，通用目标未完成。

完整和弦范围之外的空洞，仅可归属给独立识别、完全包含该空洞且与和弦墨迹框不相交的真实变音符号。符干按已确认完整字形测量。只有一个剩余源图角色和一个剩余已有音符、完整清单及唯一时序、独立调号和变音证据同时成立时，才允许修正该错音；不复制参考音高。开关 `--no-source-symbol-ownership` 精确恢复第64轮。

舒曼完整缓存两页389/401、MIDI125/479，门德尔松完整缓存四页1103/1103、MIDI1371/1371，均保持第64轮字节。33个既有缓存谱页无新提议。空洞归属17项、导出15项、真实变音保护5项及入口18项通过。第47小节7个音符经独立重新导入核对音高、谱表、声部、起点及时值。

以上三首曲均已使用参考，本轮是开发与回归，不是新谱盲测成功。首次萨蒂284/289、MIDI224/455及全部首次文件、失败尝试保留。较小图形直接叠印的反例仍未解决，不能宣称任意谱51/51或自由华彩全对。报告 `report-round65.html`，核验 `round65/final-verification.json`，限制 `round65/LIMITATIONS.md`。

'''
report='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>再修一个错音：通用识别仍未全对</title><style>body{max-width:1040px;margin:36px auto;padding:0 24px;font:17px/1.75 system-ui;color:#20323f}aside{background:#fff0d6;border-left:5px solid #a87300;padding:18px}table{width:100%;border-collapse:collapse;margin:22px 0}td,th{padding:12px;text-align:left;border-bottom:1px solid #ddd}.pair{display:flex;gap:24px;align-items:start}.pair figure{flex:1;margin:0}figure{background:#f3f6fa;padding:18px}img{max-width:100%;height:auto;max-height:660px}a{color:#09699c}@media(max-width:650px){.pair{display:block}}</style><h1>再修一个错音：通用识别仍未全对</h1><p>第65轮 · 2026-11-13 · 最终266项代码／模型／字体输入冻结</p><aside>萨蒂两页原PDF完整重新识别：严格288/289、完整46/47小节、实际MIDI448/455。比上一轮增加1个匹配，旧匹配丢失0。第47小节一个C4修正为源图D4；第46小节仍错，仍不能承诺任意谱51/51、华彩不漏音及节奏全对。</aside><table><tr><th>完整作品</th><th>严格音符事件／完整小节</th><th>实际MIDI</th><th>证据范围</th></tr><tr><td>萨蒂2页</td><td>288/289 · 46/47</td><td>448/455</td><td>原PDF完整重跑，无基线或阶段缓存</td></tr><tr><td>舒曼2页</td><td>389/401 · 16/25</td><td>125/479</td><td>完整缓存回归，保持第64轮字节</td></tr><tr><td>门德尔松4页</td><td>1103/1103 · 50/50</td><td>1371/1371</td><td>完整缓存回归，保持第64轮字节</td></tr></table><h2>完整解释符头和旁边的符号</h2><p>原恢复器在和弦外找到一个封闭空白，误当成和弦内未解释的符头。新规则要求该空洞的完整框属于一个独立正面识别的完整变音符号，且符号完整框与实际和弦墨迹框不相交。未知外部封闭图形、侵入实际和弦区域的符号和任何未解释的实际墨迹仍阻止恢复。</p><p>完整拟合字形的外边界必须覆盖原分割范围。真实符干从确认的完整字形边缘测量，避免旧的窄初始框错过符干。每个真实空心符头、共同连续符干、附点及剩余墨迹均须有归属。</p><div class="pair"><figure><img src="round62/remaining-source-measure47.png" alt="第47小节原图"><figcaption>原图第47小节：还原记号和相接的三个空心符头，最高另有同一符干的音符。</figcaption></figure><figure><img src="round65/rendered-symbol-owned-47.png" alt="实际导出第47小节重新导入"><figcaption>实际导出：完整7个源图音符。只有一个原C4改为源图D4；起点、时值、谱表和声部全部保持。独立导入逐音验证通过。</figcaption></figure></div><h2>每个已有音符也必须有源图归属</h2><p>先用独立音高及印刷音值绑定全部能精确匹配的已有音符。只有一个未匹配节点和一个剩余源图角色时，才允许提出残余绑定；还须完整源图清单、唯一事件时序、实际竖向墨迹清单、独立谱号与调号、变音证明、已有延音及表达保护同时通过。本轮没有添加或删除音符，也没有改变原有演奏起点与时值。</p><p>目标符头旁还存在属于另一音高的还原记号。新的变音排除检查在当前像素上重新确认那个完整符号和所属符头，只排除其正面识别框内的实际墨迹。所有白色像素和框外墨迹保留。伪造符号哈希、擦掉旧符号、注入真实升号均不得静默得到自然D4；精确叠印在已有符号上的另一符号仍未认证。</p><h2>验证范围与失败保留</h2><p>空洞／符干17项、导出15项、真实变音保护5项和入口18项控制通过；33个既有缓存页无新提议。伪造音高、几何、符号、重复节点、擦除真实符头、已有延音关系，以及未知图形和断符干等均阻止相应修正。关闭新规则逐字节恢复第64轮。原186项生产代码／模型／字体及260项其他旧输入保持。</p><p>最早原型曾未与第64轮输出串接，未保留较早修复，因此没有接入实际入口；初版导出测试遗漏验证器路径，未产生识别结果。原失败日志和产物保留，最终按真实音符身份核对，避免把XML和弦节点的不同排列顺序当成音符变化。</p><h2>仍缺第46小节和新谱泛化</h2><figure><img src="round62/remaining-source-measure46.png" alt="仍未修复的第46小节"><figcaption>第46小节还原记号及接触符头尚未完成安全绑定。相邻附点窗口重叠，不能把两颗附点同时算给一个音符。</figcaption></figure><p>后续研究从实际圆点清单、五线谱几何和整组一一对应关系得到唯一附点分配；擦除一个点、加入额外点和偏离谱线格点均拒绝，擦除全部点则读为无附点。研究尚未接入冻结入口，没有计入本轮识别改进。</p><p>较小实心椭圆叠在已有谱线／符头上的第63轮失败仍未解决。真实延音关系、任意字体、源图表达排版和自由华彩泛化均未认证。舒曼的实际MIDI仍显著错误，音符数量正确也不能代替节奏正确。</p><p>三首曲均已使用参考，以上属于开发和回归，没有新的盲测成功。首次萨蒂284/289、实际MIDI224/455及全部原文件保持。自由华彩不编造固定演奏时长或未印出的连音比例。</p><p><a href="round65/final-verification.json">最终核验</a> · <a href="round65/actual-complete-satie/candidate.musicxml">实际完整MusicXML</a> · <a href="round65/actual-complete-satie/candidate.mid">实际MIDI</a> · <a href="round65/LIMITATIONS.md">限制与失败</a> · <a href="round65/REPRODUCE.md">复跑说明</a> · <a href="report-round64.html">上一轮</a></p></html>'''
for p in [R/'README.md',R/'experimental/README.md']:
 text=p.read_text(encoding='utf-8');assert not text.startswith('## 当前实验入口：符号归属');p.write_text(header+text,encoding='utf-8')
(O/'stack-final-frozen.json').write_text(json.dumps(freeze,indent=2));(O/'final-verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
summary={'round':65,'date':'2026-11-13','production_checkpoint':'round45/final-verification.json','reusable_development_entrypoint':'run_source_supported.py','last_genuine_frozen_first_test':'round61/new-work-satie/first-whole-work-evaluation.json','verification':result,'general_goal_complete':False,'report':'report-round65.html'}
for name in ['evaluation-summary.json','evaluation-summary-round65.json']:(R/name).write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
for name in ['report-round65.html','report.html']:(R/name).write_text(report,encoding='utf-8')
(O/'REPRODUCE.md').write_text(header+'''Workspace F:/workspace/omr-research/general-omr
Python F:/workspace/omr-research/.venv-comparison/Scripts/python.exe -X utf8

Whole PDF: run_source_supported.py --pdf <original.pdf> --out <new-empty-directory>
Disable only this new pass with --no-source-symbol-ownership.
Never overwrite a nonempty output or any first prediction.

Five new experimental modules (source_owned_hollow_cluster, source_owned_chord_inventory, source_owned_accidental_exclusion, source_owned_chord_pitch, source_owned_chord_export) execute after recovered-chord and before document context. All266 code/model/font inputs remained frozen during final complete runs. Original186 and other260 unchanged.

The complete Satie original PDF reruns without baseline or stage caches. Complete Schumann/Mendelssohn use explicitly recorded unchanged upstream caches. Thirty-three prior cached pages and all development references are not fresh blind tests.

Do not rerun integrate.py or finalize.py; one-time guards consumed. All failures and earlier prototypes remain. The dot-matching research is not integrated and cannot be counted as a correction. General goal remains active.
''',encoding='utf-8')
print(json.dumps({'round':65,'satie_strict':a['strict'],'satie_actual_midi':a['actual_midi'],'general_goal_complete':False},indent=2))

