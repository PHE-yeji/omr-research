import ast,hashlib,html,json,re,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'round33';UN=ROOT/'round32/unseen-different-engraving';load=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
manifest=load(OUT/'entrypoint-joplin/manifest.json');assert manifest['homr_xml_boundaries_enabled']and len(manifest['pages'])==4
assert Path(manifest['pages'][-1]['candidate']).read_bytes()==(OUT/'joplin-development-v2.musicxml').read_bytes()
guard=load(OUT/'final-guard-integration.json');replay=load(OUT/'final-export-replay/results.json');assert replay['completed']==4 and replay['all4_match_entrypoint_bytes']
controls=load(OUT/'production-controls/results.json');assert controls['all_passed']and controls['passed']==19
reg=load(OUT/'production-regression/results.json');assert reg['completed']==reg['unchanged']==33 and reg['all_events_preserved']and reg['all_idempotent']
off=load(OUT/'defaultoff-verification.json');assert off['default_off']and off['candidate_unchanged_bytes']
evaluation=load(OUT/'development-evaluation.json');assert evaluation['strict_pitch_time']==[387,387]and evaluation['per_bar_native']['complete_bars']==21 and evaluation['whole_page_native']['equal']and evaluation['whole_page_native']['matches']==706
sealed=load(UN/'first-inference-frozen-result.json');assert sha(sealed['candidate'])==sealed['candidate_sha256']
# The completed initial full run and disabled path used the saved pre-guard
# exporter. Final exporter replay on all four actual inputs is byte identical.
for r in load(OUT/'production-frozen.json'):
    p=Path(r['path']);actual=Path(guard['before_guard_module'])if p==ROOT/'scripts/homr_xml_boundaries.py'else p
    assert sha(actual)==r['sha256']
for r in load(UN/'frozen-before-acquisition.json'):
    p=Path(r['path']);actual=OUT/'before-integration/run_free_cadenza.py'if p==ROOT/'run_free_cadenza.py'else p
    assert sha(actual)==r['sha256']
prod=sorted((ROOT/'scripts').glob('*.py'))+sorted((ROOT/'rhythm').glob('*.py'))+[ROOT/'run_free_cadenza.py',ROOT/'accidental-cnn/glyph_reader.py',ROOT/'accidental-cnn/experiment3/model.pt'];assert len(prod)==80
frozen=[{'path':str(p),'sha256':sha(p)}for p in prod];(OUT/'production-final-frozen.json').write_text(json.dumps(frozen,indent=2))
stack={Path(r['path'])for r in load(UN/'frozen-before-acquisition.json')}|{ROOT/'scripts/homr_xml_boundaries.py'};assert len(stack)==140
(OUT/'stack-final-frozen.json').write_text(json.dumps([{'path':str(p),'sha256':sha(p)}for p in sorted(stack)],indent=2))
for p in prod:
    if p.suffix=='.py':
        target=OUT/'code-production'/p.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target)
functions=lambda p:{n.name:ast.dump(n,include_attributes=False)for n in ast.parse(p.read_text(encoding='utf-8')).body if isinstance(n,ast.FunctionDef)}
assert functions(ROOT/'scripts/homr_xml_boundaries.py')==functions(OUT/'xml_boundaries.py')
result={'round':33,'date':'2026-11-12','new_optional_flag':'--xml-boundaries','default_enabled':False,'production_files':80,'final_stack_files':140,'post_reference_development_not_unseen_success':True,'candidate':manifest['pages'][-1]['candidate'],'candidate_sha256':sha(manifest['pages'][-1]['candidate']),'first_sealed_candidate_unchanged':sealed['candidate_sha256'],'strict_pitch_staff_onset_duration_type_ratio':[387,387],'complete_written_bars':[21,21],'independent_per_bar_native':evaluation['per_bar_native'],'whole_page_native_including_repeats':evaluation['whole_page_native'],'original_first_whole_page_native':evaluation['sealed_first_whole_page_native'],'first_aligned_note_fields_were_already':[387,387],'first_extra_zero_event_containers':4,'all_note_rest_events_preserved':True,'initial_full_pdf_entrypoint_pages':4,'initial_full_run80_hashes_verified_using_saved_preguard_module':True,'final_guards_block_ambiguous_empty_forward_repeat_and_unknown_boundary_metadata':True,'unresolved_other_page_boundary_reviews':1,'final_export_replay_pages_identical':[4,4],'default_off_bytes_unchanged':True,'production_controls':[19,19],'previous_pages_identical':[33,33],'idempotent':True,'general_goal_complete':False,'full_score_and_expressions_certified':False,'upstream_same_issue':{'url':'https://github.com/liebharc/homr/issues/213','status_at_check':'OPEN','maintainer_response':'Please make a PR with the fix and make sure to add unit tests.','upstream_merged_fix_not_found':True},'remaining':'another genuinely prospective score after this fix; full-document stitching and all expressions/engraving; older Op15 octave ambiguities'}
(OUT/'final-verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
summary={'round':33,'date':'2026-11-12','general_goal_complete':False,'verification':result,'previous_summary':'evaluation-summary-round32.json','latest_genuine_first_test':'round32/unseen-different-engraving/first-page-evaluation.json','report':'report-round33.html'}
for name in ['evaluation-summary.json','evaluation-summary-round33.json']:(ROOT/name).write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
report='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>跨谱实测：音符正确，反复边界已修复</title><style>body{max-width:1080px;margin:36px auto;padding:0 24px;font:17px/1.7 system-ui;color:#20323f}aside{background:#fff2dc;border-left:5px solid #ae6a0a;padding:16px}.pass{background:#eaf6ee;padding:16px}table{border-collapse:collapse;width:100%}td,th{border:1px solid #d5dee6;padding:9px}img{max-width:100%}a{color:#165b9d}h1{font-size:30px}h2{font-size:23px}.muted{color:#536372}</style>
<h1>乔普林新谱验证：反复边界通用修复已接入</h1><p class="muted">2026-11-12 · 第33轮 · homr + 可选边界导出修复</p>
<p class="pass">原谱最后一页21小节、387个书写音符。开发结果：音高/谱表/起音/时值/type/ratio <b>387/387</b>，独立逐小节<b>21/21</b>，包含反复的整页独立实响<b>706/706</b>、无额外事件。最终结果来自完整四页PDF入口，并由最终导出器逐页回放确认相同。</p>
<aside><b>这是可复用修复，仍不是任意新谱必然100%的证明。</b>第一次冻结测试的387个对齐音符字段本来已经正确；失败在多出4个无事件小节和反复号落边。当前修复是在看到评价后开发，不能改称首次盲测全对。原始首次文件及失败播放结果都保持。</aside>
<h2>首次与开发成绩，采用不同口径分别报告</h2><table><tr><th>项目</th><th>首次冻结</th><th>当前开发</th></tr><tr><td>对齐原谱后的音符字段</td><td>387/387</td><td>387/387</td></tr><tr><td>原始小节序号匹配</td><td>112/387，空容器造成后续序号偏移</td><td>387/387</td></tr><tr><td>无事件空容器</td><td>4：3个仅结束标记、1个仅换行与调号</td><td>0，标记移至应属的真实边界</td></tr><tr><td>保留反复的逐小节实响</td><td>387匹配，但443输出，18/21小节完全一致</td><td>387/387，21/21小节一致</td></tr><tr><td>含反复的整页实响</td><td>参考706，输出484，130匹配</td><td>706/706，无缺失与额外事件</td></tr><tr><td>首次不含反复的评价对照</td><td>387/387，21/21；不能替代真实播放</td><td>无需该对照即可逐小节及整页通过</td></tr></table>
<h2>实际修复了什么</h2><p>起始反复号被homr生成到小节右边，尾部volta结束标记在模型已关闭小节后写入新空容器；换行、调号与反复开头又可产生独立空容器。新步骤在全部识别和拍号上下文完成后运行，不改变任何音符、休止、符点、连音比例或时序。</p>
<p>只有语义明确的无事件容器才会合并：结束标记归前一真实小节，换行与调号/谱号归下一真实小节，已知homr约定的起始反复号归当前真实小节左边。真实整小节休止、forward/backup、文字方向、未知属性、不兼容边界和缺少相邻小节均受保护。来源未知时不自动移动反复号。每个事务先在副本验证，无冲突才提交。</p>
<p>新增 <code>--xml-boundaries</code>，默认关闭。所有旧分析几何继续使用原始序号，最终清单记录前后序号映射和每次边界转移；整个音乐事件列表逐项验证保持。没有曲名、小节、目标音数或参考答案特判。</p>
<h2>原谱与实际最终输出</h2><img src="round32/unseen-different-engraving/last-page-preview.png" alt="Mutopia原版最后一页，原谱64–84小节"><img src="round33/rendered-final/page-01.png" alt="实际最终开发MusicXML经已验证导入器渲染；空白边界与反复号位置已修复"><p>第二张是当前候选的实际导出渲染。音符与播放通过不认证全部排版、符梁、延音线、力度、踏板和速度；当前符梁/部分表达仍有版式差异。</p>
<h2>复用与保护验证</h2><table><tr><th>检查</th><th>结果</th></tr><tr><td>完整PDF入口</td><td>四页完成；默认关闭另跑最后一页，原始候选字节相同</td></tr><tr><td>最终导出器</td><td>初版完整入口后增加“无事件反复容器不猜测”守卫，初始文件和失败反证保留；最终生产19/19保护检查、4/4实际入口结果回放字节一致；第二页另有1项不支持的空上下文保留复核</td></tr><tr><td>33旧页</td><td>33/33输出字节保持、XSD有效、事件列表保持和幂等通过；保持不等于旧页全部音符正确</td></tr><tr><td>最终源码</td><td>80生产文件及140项完整栈冻结、源码快照；除入口与新导出模块外识别代码/模型未改</td></tr><tr><td>前一轮拍号</td><td>完整Op.55五页12/8恢复7处，音符/休止保持；20/20专项和33旧图已接受拍号保持</td></tr></table>
<p>公开同类问题<a href="https://github.com/liebharc/homr/issues/213">homr #213</a>仍开放，维护者请求PR及单元测试。没有找到已合并的上游修复；本报告给出本地实现与实测，不冒称已上游合并。</p>
<h2>文件</h2><p><a href="round33/entrypoint-joplin/xml-boundaries/page-04.musicxml">实际最终MusicXML</a> · <a href="round33/final-verification.json">最终核验</a> · <a href="round33/development-evaluation.json">独立逐小节与整页实响</a> · <a href="round33/production-controls/results.json">19项生产保护</a> · <a href="round33/production-regression/results.json">33页生产回放</a> · <a href="round33/REPRODUCE.md">复跑</a> · <a href="round33/HANDOFF-FINAL.md">交接</a> · <a href="report-round32.html">首次冻结测试报告</a></p>
<aside>通用目标仍未完成。下一步需要在这次修复后重新冻结，再选择另一张未参与开发的谱；还需完整文档跨页拼接与所有表达的核验。原Op.53的51/51检查点与242/242华彩仅代表对应范围，自由华彩继续不强设固定时长。</aside><p class="muted">原谱Scott Joplin / Chris Sawer / Mutopia Project，排版置于公有领域。评价MusicXML为Noctave CC BY4.0。来源、许可和封存时间保存在第32轮；本轮不改写首次输出。</p></html>'''
assert all((ROOT/p).exists()for p in re.findall(r'(?:href|src)="([^"]+)"',report)if not p.startswith(('http','#')))
for name in ['report.html','report-round33.html']:(ROOT/name).write_text(report,encoding='utf-8')
header='''## 当前检查点：第33轮通用反复边界修复（2026-11-12）

新可选 `--xml-boundaries` 默认关闭。乔普林《枫叶拉格》原版最后21小节：开发音符字段387/387、独立逐小节21/21、含反复的整页实响706/706且无多余事件。完整4页入口及最终导出器4/4回放相同，关闭入口原字节保持；19/19保护检查，33旧页字节/XSD/事件/幂等保持。80生产文件及140项完整栈冻结。

这是看过参考后的开发修复，首次不改称满分。首次对齐音符本来387/387，但多4个空容器、原序号仅112/387，整页实响130匹配/484输出/706参考；原文件保持。修复无事件边界归属与homr已知起始反复右落边，不改任何音乐事件，不读参考。

通用目标仍未完成；全部文档与表达、旧Op15八度歧义及新版本后的另一真正未见谱仍待验证。原51/51和242/242仅是对应检查与华彩范围。

[当前报告](report-round33.html)、[最终MusicXML](round33/entrypoint-joplin/xml-boundaries/page-04.musicxml)、[核验](round33/final-verification.json)、[复跑](round33/REPRODUCE.md)、[交接](round33/HANDOFF-FINAL.md)。

以下保留历史，以本段为当前。

---

'''
p=ROOT/'README.md';text=p.read_text(encoding='utf-8');assert not text.startswith('## 当前检查点：第33轮');p.write_text(header+text,encoding='utf-8');print(json.dumps({k:v for k,v in result.items()if k not in ['whole_page_native_including_repeats','upstream_same_issue']},ensure_ascii=False,indent=2))
