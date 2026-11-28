import json,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round56';sys.path.insert(0,str(ROOT/'experimental'))
from source_document_ties import sha
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
actual=load(OUT/'schumann-actual-verification.json');mendel=load(OUT/'mendelssohn-cached-verification.json')
assert not actual['cached_baseline']and actual['prefix_reinferred']and not actual['upstream_reused_pages']and actual['matches_independent_development_or_previous_checkpoint_xml']
assert actual['strict']['observed']==398 and actual['strict']['matches']==364 and actual['strict']['complete_bars']==13 and actual['actual_midi']['matches']==106 and actual['actual_midi']['observed']==500
assert mendel['strict']['full_equal']and mendel['strict']['matches']==1103 and mendel['actual_midi']['full_equal']and mendel['actual_midi']['matches']==1371 and mendel['matches_independent_development_or_previous_checkpoint_xml']
assert(Path(mendel['candidate']).read_bytes()==(ROOT/'round55/cached-complete-mendelssohn-v2/candidate.musicxml').read_bytes())
assert(OUT/'disabled-body-clock/candidate.musicxml').read_bytes()==(ROOT/'round55/actual-complete-schumann-v2/candidate.musicxml').read_bytes()
frozen=load(OUT/'actual-complete-schumann/frozen-inputs.json');assert len(frozen)==217 and all(sha(r['path'])==r['sha256']for r in frozen)
assert frozen==load(OUT/'stack-integrated-frozen.json')
old=load(ROOT/'round45/stack-final-frozen.json');assert len(old)==186 and all(sha(r['path'])==r['sha256']for r in old)
first=load(ROOT/'round47/first-seal.json');assert sha(first['candidate'])==first['candidate_sha256']and all(sha(r['candidate'])==r['sha256']for r in first['pages'])
names=[p.name for p in OUT.glob('source_*.py')];assert len(names)==10 and all((ROOT/'experimental'/n).read_bytes()==(OUT/n).read_bytes()for n in names)
controls={n:load(OUT/n)for n in ['geometry-controls/results.json','flag-exclusion-0/results.json','flag-exclusion-1/results.json','source-controls-0-v2/results.json','source-controls-1-v2/results.json','joined-digit-controls/results.json','export-controls-0-v3/results.json','export-controls-1-v3/results.json','export-protection-v3/results.json','wrapper-controls/results.json']}
assert all(r['all_passed']for r in controls.values())
prior=[load(OUT/f'prior-regression-{i}-v2/results.json')for i in [0,1]];assert sum(r['completed']for r in prior)==33 and all(r['completed']==r['total']and all(not row['proposals']and row['original_candidate_unchanged']for row in r['rows'])for r in prior)
render=load(OUT/'render-verification.json');assert render['all_passed']
assert ET.tostring(ET.parse(OUT/'page1-final-v2.musicxml').getroot())==ET.tostring(ET.parse(OUT/'actual-complete-schumann/final-pages/page-01.musicxml').getroot())
compact=lambda r:{k:v for k,v in r.items()if k not in ['missing','extra']}
result={'round':56,'date':'2026-11-12','reusable_entrypoint':'run_source_supported.py','disable_new_pass':'--no-body-clock','experimental_whole_stack_entries':217,'main_production186_unchanged':True,'all_frozen_entries_unchanged_during_actual_run':True,'actual_complete_schumann_pdf_pages_reinferred':2,'actual_run_no_baseline_or_stage_cache':True,'schumann_strict_fields':actual['strict'],'schumann_actual_midi':compact(actual['actual_midi']),'schumann_candidate':actual['candidate'],'schumann_candidate_sha256':actual['candidate_sha256'],'source_body_clock_changes':actual['source_body_clock_changes'],'actual_matches_latest_independent_development':True,'existing396_pitched_nodes_retained_two_source_notes_added':True,'mendelssohn_complete_cached_pages':4,'mendelssohn_strict_fields':mendel['strict'],'mendelssohn_actual_midi':compact(mendel['actual_midi']),'mendelssohn_exact_previous55_xml':True,'disabled_body_clock_exact_previous55_xml':True,'controls':{k:{kk:vv for kk,vv in r.items()if kk in ['passed','total','all_passed']}for k,r in controls.items()},'old33_cached_pages_no_new_body_clock_proposals':True,'render':render,'first_printed3_slur_failure_preserved':'round56/source-controls-0/m10_printed_tuplet.json','original_first_predictions_and_failed_experiments_preserved':True,'post_reference_development_not_new_blind_success':True,'whole_score_expression_layout_certified':False,'free_cadenza_fixed_performance_duration_claimed':False,'general_goal_complete':False,'known_remaining':['Schumann still has omissions, extra notes, wrong pitches, rhythms, graces and ties; actual MIDI fails','One uncertain slur fragment is still treated as an unresolved source head and blocks that bar','Numeral/flag exclusion is finite supported-font evidence, not universal arbitrary-font absence','Full expression ownership, dynamics/tempo and engraving unverified','A new frozen complete-score blind success remains unproved']}
(OUT/'stack-final-frozen.json').write_text(json.dumps(frozen,indent=2));(OUT/'final-verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
summary={'round':56,'date':'2026-11-12','production_checkpoint':'round45/final-verification.json','reusable_development_entrypoint':'run_source_supported.py','last_genuine_frozen_first_test':'round47/final-verification.json','verification':result,'general_goal_complete':False,'report':'report-round56.html'}
for name in ['evaluation-summary.json','evaluation-summary-round56.json']:(ROOT/name).write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
header='''## 当前入口：补回两个漏音并恢复原图声部节奏（第56轮，2026-11-12）

新增可关闭的 `--no-body-clock` 步骤：以完整原图库存、唯一声部和小节长度证明修正既有起点/谱表/声部，保留全部396个旧音符及表达，补回两枚真实F2四分音符。五线与弧线竞争、短共用和弦干、真实符尾排除及整组符梁均独立验证。识别不到粘在弧线上的连音数字3的真实反例已保留；新增有限字体/位置像素排除，不能排除时停止节奏改写，不猜比例。

最终217项冻结文件从舒曼两页原始PDF重新识别：398个观察音符，严格364/401、完整13/25小节；实际MIDI106/479，候选500发音，仍失败。上一轮353/401、11/25、63/479保持。门德尔松四页缓存逐字节保持旧XML：1103/1103、50/50、实际MIDI1371/1371。已知作品均为参考取得后的开发，不能称新盲测成功。

20项原图反例、17项几何、74次符尾、212项粘连数字、导出保护及入口检查通过，33张旧缓存页无新提议。实际导出两处小节各11音符与4条完整声部核对通过；关闭新步骤逐字节还原第55轮。原186项生产代码/模型/字体不变；自由华彩不编造固定时长或未印比例。通用目标仍未完成。

[第56轮报告](report-round56.html)、[实际整谱候选](round56/actual-complete-schumann/candidate.musicxml)、[核验](round56/final-verification.json)、[复跑](round56/REPRODUCE.md)、[交接](round56/HANDOFF-FINAL.md)。

---

'''
p=ROOT/'README.md';s=p.read_text(encoding='utf-8');assert not s.startswith('## 当前入口：补回两个漏音');p.write_text(header+s,encoding='utf-8')
p=ROOT/'experimental/README.md';s=p.read_text(encoding='utf-8');s += '''

Round56 adds `source_body_clock.py` after the previous missing-body pass;
`--no-body-clock` disables it and exactly restores round55 Schumann bytes.
It may change source-proved existing onsets, staff/voice and one residual
pitch, and add actually proved missing paired quarters, while retaining all
existing pitched nodes, written types/dots, rests and expression children.
Competing full five-line rulers, common hollow stems, finite supported flag
exclusion and complete physical beam groups support the source inventory.
Finite numeral footprint exclusion supplements connected components so a
printed3 joined to a slur cannot bypass the rhythm veto. It infers no ratio;
possible supported numeral ink causes abstention. Protected movement metadata
also withholds the target rewrite. The exporter replays all source proof.

Final217-file actual complete Schumann PDF reinference:398 observed notes,
364/401 strict,13/25 complete bars; actual MIDI106/479 with500 events fails.
Known reference-consumed development, not a new blind success. Complete cached
Mendelssohn remains byte-identical:1103/1103,50/50,actual MIDI1371/1371.
See `round56/REPRODUCE.md`, `round56/final-verification.json` and the preserved
initial numeral counterexample. All186 original production entries unchanged.
''';p.write_text(s,encoding='utf-8')
report='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>换谱验证：可复用修正，整曲仍未全对</title><style>body{max-width:1060px;margin:40px auto;padding:0 22px;font:17px/1.75 system-ui;color:#20323f}aside{background:#fff0d6;border-left:5px solid #a66a00;padding:18px}table{border-collapse:collapse;width:100%;margin:22px 0}th,td{text-align:left;padding:12px;border-bottom:1px solid #ddd}figure{padding:18px;background:#f5f7fa}img{max-width:100%;height:auto}a{color:#09699c}code{background:#f2f4f6;padding:2px 5px}</style><h1>换谱验证：可复用修正，整曲仍未全对</h1><p>第56轮 · 2026-11-12 · 最终217项代码/模型/字体冻结</p><aside>舒曼两页原始PDF已经重新识别，补回两枚原图可证明的四分音符，并恢复错位的声部节奏。整曲实际MIDI仍失败；当前无法承诺通用51/51。已知作品是参考取得后的开发，不能称新的盲测成功。</aside><table><tr><th>完整作品检查</th><th>舒曼2页：原始PDF重新识别</th><th>门德尔松4页：完整缓存复跑</th></tr><tr><td>观察音符数</td><td>398 / 参考401</td><td>1103 / 参考1103</td></tr><tr><td>严格音符字段</td><td>364/401，之前353/401</td><td>1103/1103，旧XML逐字节保持</td></tr><tr><td>完全匹配小节</td><td>13/25，之前11/25</td><td>50/50</td></tr><tr><td>实际MIDI匹配</td><td>106/479，候选500发音；之前63/479</td><td>1371/1371，候选1371发音</td></tr><tr><td>表达与版面</td><td>未认证</td><td>未认证</td></tr></table><h2>通用规则，不按参考补音</h2><p>完整原图库存、五线音高尺、真实共用符干、附点和符梁、休止符与唯一完整声部共同决定修改。保留全部396个旧音符，显式修正源图可证明的谱表、声部、起点及一个残余错音；再补入两枚与已拥有全音符相邻的实际F2四分音符。所有旧音符表达、休止和方向文本的原有符号位置保留。推断不读取参考、不按曲名、小节编号或目标音符数触发。关闭新步骤逐字节还原第55轮结果。</p><figure><img src="round56/rendered-source-body-clock-6.png" alt="第6小节实际导出"><figcaption>第6小节实际导出：回到上谱表的F4二分音符、保留休止后的F3/C4和弦，低音F2四分音符与全音符同时存在。11个音符的音高、谱表、声部、起点和时值经独立导入核对。</figcaption></figure><figure><img src="round56/rendered-source-body-clock-10.png" alt="第10小节实际导出"><figcaption>第10小节实际导出：短空心和弦干与整组符梁证据完整后补回F2四分音符。四条声部各4拍。旧连线和表达的原图正确性未据此认证。</figcaption></figure><h2>保留了真实失败，并补上拒绝条件</h2><p>第一次注入的打印3粘在弧线上，原有连通块和分离读法都未读出，程序仍错误提议普通节奏。该图、提议和日志保持。新增有限字体/字号/位置的数字笔画像素排除：即使与弧线粘连，也必须有足够实际白像素排除支持的2–9数字；不能排除就停止节奏修改，不猜连音比例。这仅覆盖有限支持族，不能代表任意字体与位置的万能数字检测。</p><p>20项真实原图擦除/注入、17项五线/共用干几何、74次符尾、212项粘连数字检查均通过；导出伪造计划、旧表达、连音线、受保护时间移动与入口检查通过。33张旧缓存谱页无新提议。首次预测、所有旧失败和第55轮完整结果均保留。新音符没有虚构表达或XML标识。</p><h2>仍需解决</h2><p>舒曼仍有漏音、额外音符、错音、节奏、装饰音和连线问题，实际播放匹配只有106/479。一个细弧线片段仍被作为未解决符头证据保留，阻止该小节自动修改；不会为凑数量直接删掉。全谱力度/速度/表达归属与排版没有认证；冻结之后的全新完整乐谱泛化成功尚未证明。自由华彩不增加固定演奏时长或未印连音比例。</p><p><a href="round56/actual-complete-schumann/candidate.musicxml">实际整谱候选</a> · <a href="round56/final-verification.json">核验数据</a> · <a href="round56/REPRODUCE.md">复跑与边界</a> · <a href="report-round55.html">上一轮</a></p></html>'''
for n in ['report-round56.html','report.html']:(ROOT/n).write_text(report,encoding='utf-8')
print(json.dumps({'frozen_entries':217,'schumann_strict':actual['strict'],'schumann_actual_midi':compact(actual['actual_midi']),'mendelssohn_actual_midi':compact(mendel['actual_midi']),'general_goal_complete':False}))
