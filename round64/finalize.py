"""Publish this checkpoint only after all owning complete runs pass the gates."""
import hashlib
import json
import xml.etree.ElementTree as ET
from pathlib import Path

R = Path(__file__).resolve().parents[1]
O = R / 'round64'
load = lambda p: json.loads(Path(p).read_text(encoding='utf-8'))
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
normal = lambda p: ET.tostring(ET.parse(p).getroot())
assert not (O / 'final-verification.json').exists(), 'One-time finalization already completed'
a = load(O / 'satie-actual-verification.json')
s = load(O / 'schumann-cached-verification.json')
m = load(O / 'mendelssohn-cached-verification.json')
e = load(O / 'development-evaluation-v1.json')
assert (a['strict']['matches'], a['strict']['observed'], a['strict']['complete_bars']) == (287, 289, 45)
assert (a['actual_midi']['matches'], a['actual_midi']['observed']) == (447, 455)
assert a['matches_development_or_previous63_xml'] and not a['cached_baseline'] and a['prefix_reinferred'] and not a['upstream_reused_pages']
assert (s['strict']['matches'], s['actual_midi']['matches']) == (389, 125) and s['matches_development_or_previous63_xml']
assert m['strict']['full_equal'] and m['actual_midi']['full_equal'] and m['matches_development_or_previous63_xml']
for name, old in [('cached-complete-schumann', 'cached-complete-schumann-v2'), ('cached-complete-mendelssohn', 'cached-complete-mendelssohn')]:
    assert (O / name / 'candidate.musicxml').read_bytes() == (R / 'round63' / old / 'candidate.musicxml').read_bytes()
assert (O / 'disabled-pitch-preserving-reflow/candidate.musicxml').read_bytes() == (R / 'round63/actual-complete-satie/candidate.musicxml').read_bytes()
freeze = load(O / 'stack-integrated-frozen.json')
assert len(freeze) == 261 and all(sha(q['path']) == q['sha256'] for q in freeze)
for name in ['actual-complete-satie', 'cached-complete-schumann', 'cached-complete-mendelssohn', 'disabled-pitch-preserving-reflow']:
    assert freeze == load(O / name / 'frozen-inputs.json')
assert (e['actual_midi']['old_matching_events_lost'], e['actual_midi']['new_matching_events_gained']) == (0, 2)
controls = {name: load(O / name / 'results.json') for name in ['controls-0-v4', 'controls-1-v3', 'pitch-guard-controls-v1', 'wrapper-controls']}
assert all(q['all_passed'] for q in controls.values())
prior = [load(O / f'prior-regression-{i}-v1/results.json') for i in [0, 1]]
assert sum(q['completed'] for q in prior) == 33 and all(q['completed'] == q['total'] and all(not r['proposals'] and r['original_candidate_unchanged'] for r in q['rows']) for q in prior)
assert load(O / 'owning-import-verification.json')['all_passed'] and load(O / 'render-verification.json')['all_passed']
proto = load(O / 'prototype-frozen.json')
assert len(proto) == 2 and all(sha(q['path']) == q['sha256'] and Path(q['path']).read_bytes() == (R / 'experimental' / Path(q['path']).name).read_bytes() for q in proto)
original = load(R / 'round45/stack-final-frozen.json')
assert len(original) == 186 and all(sha(q['path']) == q['sha256'] for q in original)
changed = {'run_source_supported.py', 'source_recovered_chord_clock.py', 'source_recovered_chord_export.py'}
old = load(R / 'round63/stack-final-frozen.json')
assert sum(Path(q['path']).name not in changed and sha(q['path']) == q['sha256'] for q in old) == 258
for path in [R / 'round47/first-seal.json', R / 'round61/new-work-satie/first-seal.json']:
    seal = load(path)
    assert sha(seal['candidate']) == seal['candidate_sha256'] and all(sha(q['candidate']) == q['sha256'] for q in seal['pages'])
assert normal(O / 'assembled-development-v1/candidate.musicxml') == normal(O / 'actual-complete-satie/candidate.musicxml')
page = load(O / 'actual-complete-satie/page-01/recovered-chord-audit.json')
assert page['added_pitched_notes'] == 1 and page['removed_proved_duplicate_ordinals'] == [18, 62]
remaining = [q['measure_index'] for q in a['rows'] if not q['strict_complete']]
assert remaining == [46, 47]
result = {
    'round': 64, 'date': '2026-11-12', 'entrypoint': 'run_source_supported.py',
    'disable_new_behavior': '--no-pitch-preserving-reflow', 'frozen_entries': 261,
    'all_owning_inputs_unchanged_during_complete_runs': True,
    'original186_production_model_font_entries_unchanged': True,
    'previous258_other_inputs_unchanged': True, 'both_modified_modules_loaded_from_owning_directory': True,
    'actual_original_satie_pdf_reinferred_pages': 2,
    'satie_strict': a['strict'], 'satie_actual_midi': a['actual_midi'],
    'satie_candidate': a['candidate'], 'satie_candidate_sha256': a['candidate_sha256'],
    'previous63': {'strict_matches': 286, 'observed': 290, 'complete_bars': 44, 'actual_midi_matches': 445, 'actual_midi_observed': 457},
    'first_satie_score_preserved': {'strict_matches': 284, 'expected': 289, 'observed': 290, 'complete_bars': 42, 'actual_midi_matches': 224, 'actual_midi_expected': 455, 'actual_midi_observed': 283},
    'source_recovered_chord_changes': a['source_recovered_chord_changes'],
    'actual_first_page_audit': page,
    'source_supported_document_volta_changes': a['source_supported_document_volta_changes'],
    'new_behavior_preserves_all_retained_pitches_accidentals_and_written_values': True,
    'adding_pitch_still_requires_source_key_and_sign_proofs': True,
    'rest_glyphs_not_invented_for_initial_silence': True,
    'old_matching_midi_events_lost': 0, 'new_matching_midi_events_gained': 2,
    'schumann_complete_cached_pages': 2, 'schumann_strict': s['strict'], 'schumann_actual_midi': s['actual_midi'], 'schumann_exact_round63_bytes': True,
    'mendelssohn_complete_cached_pages': 4, 'mendelssohn_strict': m['strict'], 'mendelssohn_actual_midi': m['actual_midi'], 'mendelssohn_exact_round63_bytes': True,
    'disabled_new_behavior_exact_round63_bytes': True,
    'controls': {k: {kk: q[kk] for kk in ['all_passed', 'passed']} for k, q in controls.items()},
    'prior33cached_pages_no_new_proposals_originals_unchanged': True,
    'render_verification': load(O / 'render-verification.json'),
    'known_remaining_failure_bars': remaining,
    'all_first_predictions_and_failed_outputs_retained': True,
    'small_ellipse_overprinted_on_owned_ledger_remains_unsupported_not_counted_as_pass': True,
    'last_page_adjacent_natural_domain_research_not_integrated': True,
    'reference_consumed_development_not_new_blind_success': True,
    'free_cadenza_fixed_performance_duration_or_unprinted_ratio_invented': False,
    'general_goal_complete': False,
}
header = '''## 当前实验入口：保留音高的去重与时序修复（第64轮，2026-11-12）

萨蒂原两页PDF在最终261项冻结输入下完整重新识别：严格287/289（观察289）、45/47完整小节、实际MIDI447/455（观察455）。比第63轮新增2个发音匹配、旧匹配丢失0。第5小节的空重复音删除，所有保留音高、临时记号、印刷时值与表达保持；第46、47小节仍错误，通用目标未完成。

本轮修复旧规则对行首调号证明的不当依赖：没有增加音高的时序／空重复修正，不再因无关的旧调号读取失败而停止；实际扫描到的行首符号仍需正面解释。新增音符继续要求原有调号及临时记号证明。开关 `--no-pitch-preserving-reflow` 精确恢复第63轮输出。

舒曼完整缓存两页389/401、MIDI125/479，门德尔松完整缓存四页1103/1103、MIDI1371/1371，均保持第63轮字节。33个既有缓存谱页无新提议。两组导出控制16项、音高／延音保护3项及入口18项通过；独立重新导入核对新修小节全部6音符与休止。

三首曲均已使用参考，属于开发和回归，不是新谱盲测成功。首次萨蒂严格284/289、MIDI224/455及所有首次文件、失败尝试保留。较小叠印反例仍未解决，不计为通过。自由华彩保持自由记谱，不编造固定演奏时长。报告 `report-round64.html`，核验 `round64/final-verification.json`，限制 `round64/LIMITATIONS.md`。

'''
report = '''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>跨谱复用测试：仍未整曲全对</title><style>body{max-width:1040px;margin:36px auto;padding:0 24px;font:17px/1.75 system-ui;color:#20323f}aside{background:#fff0d6;border-left:5px solid #a87300;padding:18px}table{width:100%;border-collapse:collapse;margin:22px 0}td,th{padding:12px;text-align:left;border-bottom:1px solid #ddd}.pair{display:flex;gap:24px;align-items:start}.pair figure{flex:1;margin:0}figure{background:#f3f6fa;padding:18px}img{max-width:100%;height:auto}a{color:#09699c}@media(max-width:650px){.pair{display:block}}</style><h1>跨谱复用测试：仍未整曲全对</h1><p>第64轮 · 2026-11-12 · 261项代码、模型及字体输入冻结</p><aside>萨蒂两页原PDF完整重新识别：严格287/289、完整45/47小节、实际MIDI447/455。多余音符消除，两个原有音高错误仍在；音符总数相等不代表全部正确。本轮新增2个发音匹配，旧匹配丢失0。仍不能承诺任意谱51/51、华彩不漏音及节奏全对。</aside><table><tr><th>完整作品</th><th>严格音符事件／完整小节</th><th>实际MIDI</th><th>证据范围</th></tr><tr><td>萨蒂2页</td><td>287/289 · 45/47</td><td>447/455</td><td>原PDF完整重跑，无基线或阶段缓存</td></tr><tr><td>舒曼2页</td><td>389/401 · 16/25</td><td>125/479</td><td>完整缓存回归，第63轮字节保持</td></tr><tr><td>门德尔松4页</td><td>1103/1103 · 50/50</td><td>1371/1371</td><td>完整缓存回归，第63轮字节保持</td></tr></table><h2>修正不必要的阻断条件</h2><p>第5小节的真实符头清单、唯一时序和重复音归属均已通过；精确执行跟踪确认阻断点是旧行首调号读取失败。该读取依赖附近首个带音高的符头，而此谱开头四小节的高音谱表只有休止。本轮只允许在所有保留音高、变音与印刷时值完全不变时继续时序和空重复修正。增加音符仍须原有调号和临时记号证明，实际行首墨迹仍须解释。</p><div class="pair"><figure><img src="round62/remaining-source-measure5.png" alt="第5小节源图"><figcaption>原图第5小节：独立符头、共同符干及真实同时列确定事件清单与进入位置。</figcaption></figure><figure><img src="round64/rendered-pitch-preserving-5.png" alt="第5小节实际导出重新导入"><figcaption>删除经源图证明的空重复。独立重新导入核对全部6个音符的音高、谱表、声部、起点、时值及休止。</figcaption></figure></div><h2>回归与反例</h2><p>16项导出控制、3项音高与延音保护、18项入口检查通过；33个既有缓存页无新提议。篡改保留音高或变音、擦除真实符头、添加未分割音符、给重复节点加表达、已有延音关系、伪造时序或调号证明等均阻止相应修改。关闭新开关精确恢复第63轮；原186项生产代码／模型／字体和其余258项旧输入保持。</p><p>测试曾混用旧导出模块，实际导入路径检查发现并纠正了这一问题；另一个伪造音高反例曾写入原值，修成真实变更后重跑通过。原失败记录保留，不能当作识别正确或识别失败的证据。</p><h2>最后两小节仍未修正</h2><p>第46、47小节还存在临时记号和音高错误。只读研究发现第47小节一个真实还原记号旁的白色封闭区域，位于原被删符头和实际墨迹审计框之外，被当前恢复器误当成和弦内额外空洞。当前入口仍拒绝该恢复，没有忽略这个区域来凑分；后续须独立解释符号边界、归属及每个现存音符。</p><div class="pair"><figure><img src="round62/remaining-source-measure46.png" alt="仍有错误的第46小节原图"><figcaption>第46小节原图：还原记号及完整和弦需要独立音高绑定。</figcaption></figure><figure><img src="round62/remaining-source-measure47.png" alt="仍有错误的第47小节原图"><figcaption>第47小节原图：恢复真实符头仍不足以自动修正现存错音。</figcaption></figure></div><p>第63轮较小椭圆叠在既有加线和符头之间的失败反例仍未解决。完整物理大小字形反例通过，不证明任意叠印安全。完整源图表达位置、真正延音关系、任意字体与自由华彩泛化亦未认证。</p><p>以上三首完整曲均已使用参考，本轮属于开发和回归；没有新的冻结首测成功。首次萨蒂284/289、实际MIDI224/455及所有首份文件保持。自由华彩不编造固定演奏时长或未印出的连音比例。</p><p><a href="round64/final-verification.json">最终核验</a> · <a href="round64/actual-complete-satie/candidate.musicxml">实际完整MusicXML</a> · <a href="round64/actual-complete-satie/candidate.mid">实际MIDI</a> · <a href="round64/LIMITATIONS.md">限制与保留失败</a> · <a href="round64/REPRODUCE.md">复跑说明</a> · <a href="report-round63.html">上一轮</a></p></html>'''
for path in [R / 'README.md', R / 'experimental/README.md']:
    text = path.read_text(encoding='utf-8')
    assert not text.startswith('## 当前实验入口：保留音高')
    path.write_text(header + text, encoding='utf-8')
(O / 'stack-final-frozen.json').write_text(json.dumps(freeze, indent=2))
(O / 'final-verification.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
summary = {'round': 64, 'date': '2026-11-12', 'production_checkpoint': 'round45/final-verification.json', 'reusable_development_entrypoint': 'run_source_supported.py', 'last_genuine_frozen_first_test': 'round61/new-work-satie/first-whole-work-evaluation.json', 'verification': result, 'general_goal_complete': False, 'report': 'report-round64.html'}
for name in ['evaluation-summary.json', 'evaluation-summary-round64.json']:
    (R / name).write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
for name in ['report-round64.html', 'report.html']:
    (R / name).write_text(report, encoding='utf-8')
(O / 'REPRODUCE.md').write_text(header + '''Workspace: F:/workspace/omr-research/general-omr
Python: F:/workspace/omr-research/.venv-comparison/Scripts/python.exe -X utf8

Whole PDF: run_source_supported.py --pdf <original.pdf> --out <new-empty-directory>
Disable only this round's behavior with --no-pitch-preserving-reflow.
Disable the complete recovered-chord pass with --no-recovered-chord.
Never reuse a nonempty output or overwrite the first predictions.

Only two existing experimental modules and the wrapper changed. All261 code/model/font inputs remained frozen during final complete runs. The33 cached-page regressions are not fresh model inference. The complete Schumann and Mendelssohn runs reuse unchanged upstream caches with hashes; Satie runs the original two-page PDF without either cache.

Do not rerun integrate.py or finalize.py; one-time guards are consumed.
All failed control setups and the older small-overprint failure remain in place.
Last-page geometry/sign research is not integrated or counted as a correction.
No new blind work was evaluated in this checkpoint. The general goal stays active.
''', encoding='utf-8')
print(json.dumps({'round': 64, 'satie_strict': a['strict'], 'satie_actual_midi': a['actual_midi'], 'general_goal_complete': False}, indent=2))
