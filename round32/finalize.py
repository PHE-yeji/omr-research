"""Publish only after the full production and sealed new-page checks finish."""
import datetime,hashlib,html,json,re,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round32';NEW=OUT/'unseen-different-engraving'
load=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
meter=load(OUT/'full-meter-verification.json');reg=load(OUT/'numeric-regression-verification.json');ev=load(NEW/'first-page-evaluation.json');sealed=load(NEW/'first-inference-frozen-result.json');intake=load(NEW/'reference-intake.json')
assert meter['source_meter_replacements']==7 and meter['note_rest_events_unchanged_all_pages']
assert reg['actual_source_pages']==33 and reg['production_controls']==[20,20]
frozen=load(NEW/'frozen-before-acquisition.json');assert len(frozen)==139 and all(sha(r['path'])==r['sha256']for r in frozen)
assert sha(sealed['candidate'])==sealed['candidate_sha256']and sealed['completed_utc']<intake['acquisition_started_utc']
assert ev['entire_preselected_page'] and len(ev['comparisons'][-1]['rows'])==21
assert ev['reference_map']['source_mapping_visually_verified']
production=load(OUT/'production-frozen.json');assert len(production)==79 and all(sha(r['path'])==r['sha256']for r in production)
for r in production:
    p=Path(r['path'])
    if p.suffix=='.py':
        target=OUT/'code-production'/p.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target)
baseline,candidate=ev['comparisons'];native=ev['native_totals']['candidate']
result={'round':32,'date':'2026-11-12','verified_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'production_files':79,'frozen_new_test_files':139,'all_frozen_files_unchanged':True,'source_meter_full_document':meter,'numeric_regression':reg,'new_work':ev['work'],'new_page_first_result':{k:v for k,v in candidate.items()if k!='rows'},'native_first_result':native,'native_no_repeat_control':ev['native_no_repeat_evaluation_only_totals']['candidate'],'new_page_full_success':candidate['full_page_pass']and native['complete_bars']==21,'new_result_is_post_reference_development':False,'original_new_candidate_sha256':sealed['candidate_sha256'],'first_inference_sealed_before_reference_acquisition':True,'prior_failures_preserved':{'Op55':[102,202],'Op62':[143,155],'original_Op53_selected_checks':[51,51],'original_Op53_cadenza_notes':[242,242]},'general_goal_complete':False}
(OUT/'final-verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
summary={'round':32,'date':'2026-11-12','general_goal_complete':False,'verification':result,'previous_summary':'evaluation-summary-round31.json','latest_frozen_first_test':'round32/unseen-different-engraving/first-page-evaluation.json','report':'report-round32.html'}
for name in ['evaluation-summary.json','evaluation-summary-round32.json']:(ROOT/name).write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
strict=f"{candidate['strict_matches']}/{candidate['source_notes']}";base=f"{baseline['strict_matches']}/{baseline['source_notes']}";independent=f"{native['matches']}/{native['expected']}";bars=f"{candidate['complete_bars']}/21"
verdict='本页首次全部通过'if result['new_page_full_success']else'本页首次没有全部通过，尚不能承诺任意新谱无错'
table=''.join('<tr>'+''.join('<td>'+html.escape(str(x))+'</td>'for x in [r['source_label'],r['reference_measure_index'],r['expected_notes'],r['observed_notes'],r['strict_matches'],r['note_rhythm_matches'],'通过'if r['complete_measure']else'未全对'])+'</tr>'for r in candidate['rows'])
report=f'''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>跨排版实测：乔普林枫叶拉格</title><style>body{{max-width:1080px;margin:36px auto;padding:0 24px;font:17px/1.7 system-ui;color:#20323f}}aside{{background:#fff2dc;border-left:5px solid #ae6a0a;padding:16px}}table{{border-collapse:collapse;width:100%}}td,th{{border:1px solid #d5dee6;padding:7px}}img{{max-width:100%}}a{{color:#165b9d}}.muted{{color:#536372}}h1{{font-size:30px}}h2{{font-size:23px}}</style>
<h1>用乔普林《枫叶拉格》检验复用性</h1><p class="muted">2026-11-12 · 第32轮 · 整张预选最后一页，原谱64–84小节</p>
<aside><b>{verdict}。</b>音高、谱表、起音、时值、音符类型和连音比例等严格字段为{strict}；完整小节{bars}。保留反复标记的逐小节独立导入匹配{independent}，但实际生成443次事件，参考为387次；仅18/21小节完全相同。去反复评价对照为387/387、21/21，这不是原始播放通过。原始homr同口径为{base}。这些是首次冻结结果，不以参考答案修改识别后替换。</aside>
<h2>为什么本轮能检验复用性</h2><p>模型、代码、字体及入口139个文件在选谱前冻结。随后选择此前实验未开发的乔普林作品，使用Mutopia2011版LilyPond原始排版，测试整张最后一页；为拍号上下文实际推理全部4页。完整识别与拍号流程结束后封存候选SHA，之后才获取MusicXML及原始LilyPond进行评价。预训练是否见过这首曲未知；这里的“未见”仅指当前实验开发和取样流程。</p>
<p>参考MusicXML保留反复结构，包含编号0的弱起。本轮按原始LilyPond和实际PDF确认21个书写小节，标签64–84。候选多出4个没有音符的小节，其中3个仅有反复线、1个仅有换行与调号；评价对齐这些空结构后为387/387，未经对齐的原始小节序号仅112/387。原文件未改写，结构仍判失败。原谱中的两个不同结尾均纳入；不挑选成功小节，不把数量齐全当成音高与节奏全对。</p>
<img src="round32/unseen-different-engraving/last-page-preview.png" alt="预选完整最后一页，64–84小节，包括两个反复结尾">
<table><tr><th>原谱小节</th><th>参考文件序号</th><th>原谱音符</th><th>输出音符</th><th>严格匹配</th><th>节奏字段匹配</th><th>小节</th></tr>{table}</table>
<p>逐音缺失、额外事件及独立实响差异保存在<a href="round32/unseen-different-engraving/first-page-evaluation.json">完整首次评价</a>。节奏字段单独通过不代表该音的音高正确；音高数量匹配也不代表它位于正确时刻。连线、力度、踏板及全部版面没有获得整页认证。</p>
<h2>完整PDF拍号修复已实际跑通</h2><p>肖邦Op.55 No.2原始五页PDF从头重跑，原谱首页两行独立印刷12/8确认上下文。后续共7个6/4属性恢复为12/8；五页所有音符与休止的事件列表完全保持。最后一页音符节奏字段仍202/202；加入音高仍201/202，保留原PDF降E3与参考XML降E4的来源分歧。不能用参考音高强改原谱或把渲染器修复计为识别增分。</p>
<p>新数字拍号读取支持一位和两位数字。整词字形、独立数字、五线位置和上下对齐共同提供证据；无法确认的半个拍号停止继承。原有单字分类器保持，识别不读参考文件或按曲名和目标音数改答案。无固定比例的自由华彩继续保留自由记谱，不声明固定演奏时长。</p>
<table><tr><th>检查</th><th>实际结果与限制</th></tr><tr><td>完整五页入口</td><td>79项生产文件全程不变，7次拍号替换，五页音符/休止事件保持</td></tr><tr><td>生产专项反证</td><td>20/20，含擦除数字、不同列、双谱表不一致、错误顺序、缺页、不同长度和自由拍保护；内含两字体24/24合成拍号检查</td></tr><tr><td>33张原始源图</td><td>已接受拍号33/33保持，只有2张有已接受数字拍号；30张存在复核假设，新复核会保守中止继承。此结果不认证33页音符全部正确</td></tr><tr><td>首次失败保留</td><td>Op.55首次102/202、Op.62首次143/155保持原SHA；本次新谱也封存首次文件</td></tr></table>
<h2>结果与复跑文件</h2><p><a href="round32/unseen-different-engraving/first-inference-frozen-result.json">新谱首次封存</a> · <a href="round32/unseen-different-engraving/reference-map.json">原谱与候选空结构映射</a> · <a href="round32/final-verification.json">最终验证</a> · <a href="round32/full-meter-verification.json">完整PDF拍号验证</a> · <a href="round32/numeric-regression-verification.json">33页及专项验证</a> · <a href="round32/REPRODUCE.md">复跑</a> · <a href="round32/HANDOFF-FINAL.md">交接</a> · <a href="report-round31.html">上一轮</a></p>
<p class="muted">原谱：Scott Joplin / Chris Sawer / Mutopia Project，排版者置于公有领域。评价MusicXML：Noctave，CC BY4.0。<a href="round32/unseen-different-engraving/source.json">输入来源</a>及<a href="round32/unseen-different-engraving/reference-intake.json">评价来源与封存时间</a>。所有早期失败和中间文件保留；通用目标仍在进行。</p></html>'''
for name in ['report.html','report-round32.html']:(ROOT/name).write_text(report,encoding='utf-8')
header=f'''## 当前检查点：第32轮跨排版首次测试（2026-11-12）

通用目标未完成。乔普林《枫叶拉格》Mutopia原版最后一整页64–84共21小节：首次严格字段{strict}、完整小节{bars}，独立实响{independent}；原始homr严格{base}。139项在选谱前冻结，全部4页完成后封存，再取得参考。未用参考改写首次结果。原始LilyPond与PDF确认21个书写小节映射；候选多4个空结构小节；模型预训练接触未知。

完整Op.55五页重跑确认12/8并替换7处6/4，所有音符与休止事件保持；开发末页节奏202/202、含音高201/202，PDF/XML八度分歧保留。拍号生产反证20/20（含两字体合成矩阵24/24），33旧页已接受数字拍号保持，30页的复核假设会保守中止继承，不称33页音符满分。79生产文件冻结。原始51/51与242/242仅是早先选定检查/华彩段成绩。

[当前报告](report-round32.html)、[最终验证](round32/final-verification.json)、[新谱首次逐音评价](round32/unseen-different-engraving/first-page-evaluation.json)、[复跑](round32/REPRODUCE.md)、[交接](round32/HANDOFF-FINAL.md)。

以下保留历史记录，以本段为当前。

---

'''
readme=ROOT/'README.md';old=readme.read_text(encoding='utf-8');assert not old.startswith('## 当前检查点：第32轮');readme.write_text(header+old,encoding='utf-8')
links=re.findall(r'(?:href|src)="([^"]+)"',report);assert all((ROOT/p).exists()for p in links if not p.startswith(('http','#')))
print(json.dumps({'strict':strict,'baseline':base,'independent':independent,'complete_bars':bars,'verdict':verdict,'all_local_links_exist':True,'general_goal_complete':False},ensure_ascii=False,indent=2))
